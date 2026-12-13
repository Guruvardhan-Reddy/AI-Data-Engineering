from retail_etl.loading.incremental_loader import calculate_sha256


def test_same_file_returns_same_checksum(tmp_path):
    file_path = tmp_path / "sales.csv"
    file_path.write_text("order_id,net_sales\n1001,500\n")

    checksum_1 = calculate_sha256(file_path)
    checksum_2 = calculate_sha256(file_path)

    assert checksum_1 == checksum_2


def test_changed_file_returns_different_checksum(tmp_path):
    file_path = tmp_path / "sales.csv"

    file_path.write_text("order_id,net_sales\n1001,500\n")
    checksum_1 = calculate_sha256(file_path)

    file_path.write_text("order_id,net_sales\n1001,700\n")
    checksum_2 = calculate_sha256(file_path)

    assert checksum_1 != checksum_2


def test_checksum_is_sha256_length(tmp_path):
    file_path = tmp_path / "sales.csv"
    file_path.write_text("sample data")

    checksum = calculate_sha256(file_path)

    assert len(checksum) == 64
