from app.links import resolve_product_link, rewrite_all_links


def test_rezz_resolves_to_each_store_product_page():
    assert resolve_product_link("Rezz update terbaru", {}, "al_store") == (
        "https://al-store.biz.id/produk/615ba2f5ad475bd9a3aad31f/rezzx_mods_android_ios/"
    )
    assert resolve_product_link("Rezz update terbaru", {}, "alxitter") == (
        "https://alxitter.web.id/produk/5b9264f00a36f93ca1555840/rezzx_mods_android_ios/"
    )


def test_known_product_slug_resolves_for_update_message():
    assert resolve_product_link("Drip Client APKMOD update terbaru", {}, "al_store") == (
        "https://al-store.biz.id/produk/406e3ffe342cbad249fff264/drip_client_apkmod/"
    )


def test_source_url_is_removed_not_replaced_with_homepage():
    assert "al-store.biz.id | ALXITTER" not in rewrite_all_links(
        "Update produk https://drip.example/product/123"
    )
