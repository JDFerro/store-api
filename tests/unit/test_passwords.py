from app.security.passwords import PasswordHasher

hasher = PasswordHasher(rounds=4)


def test_hash_is_salted_and_verifiable():
    first, second = hasher.hash("S3cret-pass"), hasher.hash("S3cret-pass")
    assert first != second  # different salt each time
    assert hasher.verify("S3cret-pass", first)
    assert not hasher.verify("other", first)


def test_verify_returns_false_for_malformed_hash():
    assert hasher.verify("anything", "not-a-bcrypt-hash") is False


def test_dummy_hash_is_a_valid_hash_used_to_equalise_timing():
    assert hasher.verify("padding-to-equalize-response-time", hasher.dummy_hash)
