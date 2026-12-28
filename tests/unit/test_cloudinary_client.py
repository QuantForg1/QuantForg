from app.infrastructure.media.cloudinary import cloudinary_config, sign


def test_config_parsing() -> None:
    cfg = cloudinary_config("cloudinary://key123:secretXYZ@democloud")
    assert cfg is not None
    assert (cfg.cloud_name, cfg.api_key, cfg.api_secret) == (
        "democloud",
        "key123",
        "secretXYZ",
    )
    assert cloudinary_config("") is None
    assert cloudinary_config("https://x:y@z") is None
    assert cloudinary_config("cloudinary://onlykey@cloud") is None


def test_signature_matches_cloudinary_scheme() -> None:
    # Example from Cloudinary's docs: sorted params, '&'-joined, secret appended, SHA-1.
    params = {
        "public_id": "sample_image",
        "timestamp": "1315060510",
        "eager": "w_400,h_300,c_pad|w_260,h_200,c_crop",
    }
    assert sign(params, "abcd") == "bfd09f95f331f558cbd1320e67aa8d488770583e"
