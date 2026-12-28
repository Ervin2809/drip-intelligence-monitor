from app.links import resolve_product_link


def test_only_explicit_store_mapping_is_used():
    mapping = {
        "rezz": {
            "al_store": "https://al-store.biz.id/product/rezz",
            "alxitter": "https://alxitter.web.id/product/rezz",
        }
    }
    assert resolve_product_link("Update Rezz", mapping, "al_store") == "https://al-store.biz.id/product/rezz"
    assert resolve_product_link("Update unknown", mapping, "al_store") is None
    mapping["rezz"]["al_store"] = "https://evil.example/rezz"
    assert resolve_product_link("Update Rezz", mapping, "al_store") is None
