from scripts.package_lambdas import archive_info, normalized_source_bytes


def test_lambda_source_normalization_is_cross_platform():
    windows_source = b"def handler():\r\n    return True\r\n"
    linux_source = b"def handler():\n    return True\n"

    assert normalized_source_bytes(windows_source) == normalized_source_bytes(
        linux_source
    )
    assert normalized_source_bytes(linux_source).endswith(b"\n")


def test_lambda_zip_metadata_is_cross_platform():
    info = archive_info()

    assert info.create_system == 0
    assert info.date_time == (2020, 1, 1, 0, 0, 0)
