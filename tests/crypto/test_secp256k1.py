import hashlib

import pytest

from rubix.crypto.secp256k1 import Secp256k1Keypair, secp256k1_verify

def test_secp256k1_keypair_from_private_key():
    """Test the generation of a Secp256k1 keypair from a private key."""
    private_key_hex = "1e99423a4edf5c3d2e8f6b8c3f4e5d6c7b8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c"
    private_key_bytes = bytes.fromhex(private_key_hex)

    keypair = Secp256k1Keypair.from_private_key(private_key_bytes)

    assert isinstance(keypair, Secp256k1Keypair)
    assert keypair.public_key is not None
    assert isinstance(keypair.public_key, str)
    assert len(keypair.public_key) == 130, f"expected compressed public key length of 130 hex characters, got {len(keypair.public_key)}"

def test_secp256k1_keypair_from_mnemonic_seed():
    """Test the generation of a Secp256k1 keypair from a mnemonic seed."""
    mnemonic_seed_hex = "1884e5ddc2a5fb783f60803868cffaef1af1ce36e6686357c9c5dd6c80b63d698d78a8db3cab0404ecd3d966a00b9d51e4ac783997f78f64a1b24152e09ec524"
    mnemonic_seed_bytes = bytes.fromhex(mnemonic_seed_hex)

    keypair = Secp256k1Keypair.from_mnemonic_seed(mnemonic_seed_bytes)

    assert isinstance(keypair, Secp256k1Keypair)
    assert keypair.public_key is not None
    assert isinstance(keypair.public_key, str)
    assert len(keypair.public_key) == 130, f"expected compressed public key length of 130 hex characters, got {len(keypair.public_key)}"

def test_secp256k1_verify_valid_message():
    """Test signing and verifying a message using Secp256k1 keypair where both messages
    used for signing and verifying are the same."""

    private_key_hex = "1e99423a4edf5c3d2e8f6b8c3f4e5d6c7b8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c"
    private_key_bytes = bytes.fromhex(private_key_hex)
    
    message = hashlib.sha256(b"Test message for signing").digest()

    keypair = Secp256k1Keypair.from_private_key(private_key_bytes)
    signature = keypair.sign(message)
    assert isinstance(signature, bytes)

    # Verify the signature
    is_valid = secp256k1_verify(bytes.fromhex(keypair.public_key), message, signature)
    assert is_valid is True

def test_secp256k1_verify_invalid_message():
    """Test signing and verifying a message using Secp256k1 keypair where both messages
    used for signing and verifying are different."""

    private_key_hex = "1e99423a4edf5c3d2e8f6b8c3f4e5d6c7b8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c"
    private_key_bytes = bytes.fromhex(private_key_hex)
    
    message_1 = hashlib.sha256(b"Test message for signing").digest()
    message_2 = hashlib.sha256(b"Test message for signing ").digest()

    keypair = Secp256k1Keypair.from_private_key(private_key_bytes)
    signature = keypair.sign(message_1)
    assert isinstance(signature, bytes)

    is_valid = secp256k1_verify(bytes.fromhex(keypair.public_key), message_2, signature)
    assert is_valid is False

def test_secp256k1_sign_and_verify_hex_encoded_digest():
    """Test signing and verifying the hex encoding of a SHA-256 digest, which is what the Rubix node sends."""
    keypair = Secp256k1Keypair.from_private_key(bytes.fromhex("1e99423a4edf5c3d2e8f6b8c3f4e5d6c7b8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c"))
    message = hashlib.sha256(b"Test message for signing").hexdigest().encode()

    signature = keypair.sign(message)

    assert secp256k1_verify(bytes.fromhex(keypair.public_key), message, signature) is True
    assert signature == keypair.sign(message), "signatures should be deterministic (RFC 6979)"

def test_secp256k1_sign_and_verify_long_message():
    """Test signing a message longer than 32 bytes, like the transaction JSON the Rubix node sends for FT minting.
    As in the node, only the first 32 bytes are signed."""
    keypair = Secp256k1Keypair.from_private_key(bytes.fromhex("1e99423a4edf5c3d2e8f6b8c3f4e5d6c7b8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c"))
    public_key = bytes.fromhex(keypair.public_key)
    message = b'{"initiator":"bafybmievhchkv3sh4sr2jin6f5kqwfmi3rkgrphph5e7amwjuwu4gmzut4","owner":"' + b"x" * 15000

    signature = keypair.sign(message)

    assert secp256k1_verify(public_key, message, signature) is True
    assert secp256k1_verify(public_key, message[:32], signature) is True
    assert secp256k1_verify(public_key, b"X" + message[1:], signature) is False

def test_secp256k1_rejects_messages_shorter_than_32_bytes():
    """Messages shorter than 32 bytes are rejected: arbitrary data must be hashed first."""
    keypair = Secp256k1Keypair.from_private_key(bytes.fromhex("1e99423a4edf5c3d2e8f6b8c3f4e5d6c7b8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c"))
    signature = keypair.sign(hashlib.sha256(b"Test message for signing").digest())

    for message in [b"", b"Test message for signing", b"x" * 31]:
        with pytest.raises(ValueError, match=f"Message must be at least 32 bytes long, got {len(message)}."):
            keypair.sign(message)
        with pytest.raises(ValueError, match=f"Message must be at least 32 bytes long, got {len(message)}."):
            secp256k1_verify(bytes.fromhex(keypair.public_key), message, signature)
