from app.classifier import classify


def test_categories():
    assert classify("Produk baru: Rezz tersedia") == "new_product"
    assert classify("Server sedang maintenance") == "maintenance"
    assert classify("Sudah normal kembali") == "restored"
    assert classify("Update harga terbaru") == "price_update"
    assert classify("Stok restock ready") == "stock_update"


def test_maintenance_requires_explicit_word():
    assert classify("Server mengalami gangguan") == "other"
    assert classify("Server down, sedang dicek") == "other"
    assert classify("Ada perbaikan kecil pada fitur") == "other"
