from bip_utils import Bip32Slip10Secp256k1
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import Prehashed
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

_DIGEST_SIZE = 32  # bytes, the size of the secp256k1 group order

# Rubix signs messages as ECDSA digests, without hashing them again
_SIGNATURE_ALGORITHM = ec.ECDSA(Prehashed(hashes.SHA256()))
# RFC 6979 deterministic nonces
_DETERMINISTIC_SIGNATURE_ALGORITHM = ec.ECDSA(Prehashed(hashes.SHA256()), deterministic_signing=True)


def _ecdsa_digest(message: bytes) -> bytes:
    """Returns the part of the message that ECDSA signs: its first 32 bytes.

    ECDSA on secp256k1 only uses the leftmost 256 bits of what it signs (FIPS 186-5 section 6.4.1),
    and the Rubix node signs and verifies messages that way. It sends a 32-byte hash for DID
    registration, the 64-character hex transaction ID for transactions, and the transaction JSON
    for FT minting.
    """
    if len(message) < _DIGEST_SIZE:
        raise ValueError(f"Message must be at least {_DIGEST_SIZE} bytes long, got {len(message)}.")
    return message[:_DIGEST_SIZE]


def secp256k1_sign(private_key: bytes, message: bytes) -> bytes:
    """Signs a message using secp256k1 private key.

    Args:
        private_key (bytes): Secp256k1 private key.
        message (bytes): The message to sign, at least 32 bytes long. Only its first 32 bytes are signed.

    Returns:
        bytes: The DER encoded signature.

    Raises:
        ValueError: If the message is shorter than 32 bytes.
    """
    digest = _ecdsa_digest(message)
    key = ec.derive_private_key(int.from_bytes(private_key, "big"), ec.SECP256K1())

    return key.sign(digest, _DETERMINISTIC_SIGNATURE_ALGORITHM)


def secp256k1_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    """Verifies secp256k1 signature.

    Args:
        public_key (bytes): Compressed (33 bytes) or uncompressed (65 bytes) public key.
        message (bytes): The message that was signed, at least 32 bytes long. Only its first 32 bytes are verified.
        signature (bytes): The DER encoded signature to verify.

    Returns:
        bool: True if signature is valid, False otherwise.

    Raises:
        ValueError: If the public key is invalid, or the message is shorter than 32 bytes.
    """
    if len(public_key) not in (33, 65):
        raise ValueError(f"Invalid public key of length {len(public_key)}.")

    digest = _ecdsa_digest(message)
    key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(), public_key)

    try:
        key.verify(signature, digest, _SIGNATURE_ALGORITHM)
        return True
    except InvalidSignature:
        return False


class Secp256k1Keypair:
    def __init__(self, private_key: str, public_key: str):
        self.__private_key: str = private_key
        self.__public_key: str = public_key

    @staticmethod
    def from_mnemonic_seed(mnemonic_seed: bytes) -> 'Secp256k1Keypair':
        """Generates a Secp256k1Keypair from a mnemonic seed.

        The key is the BIP32 child at index 0 of the master key (path `m/0`).

        Args:
            mnemonic_seed (bytes): The mnemonic seed used to derive the keypair.

        Returns:
            Secp256k1Keypair: The generated Secp256k1 keypair.
        """
        bip32_child_key = Bip32Slip10Secp256k1.FromSeed(mnemonic_seed).ChildKey(0)

        private_key = bip32_child_key.PrivateKey().Raw().ToBytes()

        return Secp256k1Keypair.from_private_key(private_key)

    @staticmethod
    def from_private_key(private_key: bytes) -> 'Secp256k1Keypair':
        """Generates a Secp256k1Keypair from a private key.

        Args:
            private_key (bytes): The 32-byte private key used to derive the keypair.
        Returns:
            Secp256k1Keypair: The generated Secp256k1 keypair.
        """
        if len(private_key) != 32:
            raise ValueError(f"Private key must be 32 bytes long, got {len(private_key)}.")

        key = ec.derive_private_key(int.from_bytes(private_key, "big"), ec.SECP256K1())

        private_key_hex = private_key.hex()
        public_key_hex = key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint).hex()

        return Secp256k1Keypair(private_key_hex, public_key_hex)

    @property
    def public_key(self) -> str:
        """Returns the public key in hexadecimal format."""
        return self.__public_key

    @property
    def private_key(self) -> str:
        """Returns the private key in hexadecimal format."""
        return self.__private_key

    def sign(self, message: bytes) -> bytes:
        """Signs a message using secp256k1 private key.

        Args:
            message (bytes): The message to sign, at least 32 bytes long. Only its first 32 bytes are signed.

        Returns:
            bytes: The generated signature in bytes.
        """
        return secp256k1_sign(bytes.fromhex(self.__private_key), message)
