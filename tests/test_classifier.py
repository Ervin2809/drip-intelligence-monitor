from app.classifier import classify


def test_categories():
    assert classify("Produk baru: Rezz tersedia") == "new_product"
    assert classify("Server sedang maintenance") == "maintenance"
    assert classify("Sudah normal kembali") == "restored"
    assert classify("Update harga terbaru") == "price_update"
    assert classify("Stok restock ready") == "stock_update"
