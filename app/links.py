from __future__ import annotations

import json
import re
from urllib.parse import urlparse

STORE_LINKS = "AL-STORE: https://al-store.biz.id | ALXITTER: https://alxitter.web.id"
URL_PATTERN = re.compile(r"(?i)(?:https?://|www[.])[^ <>]+")
PRODUCT_IDS = {
    "al_store": {
    "abcd-panel-apkmod": "657ec4cc3b2ba2a8ab0dfe4c",
    "aim-hack-android-ios": "5c8f2e87c325abe39bf2f1d1",
    "alpha-regedit-ios": "e6c422b3487e4bffd082488f",
    "angry-mod-root": "79e7e51f6ee5d463c1276c7d",
    "br-mods-apkmod": "adf46ea7c19082c3a7020023",
    "br-mods-pc-panel": "c172bdc7dac9d97bbc31cbcf",
    "br-mods-root": "f647d1110334911d75189931",
    "cheats-gpt-root": "8cbe8fa3792583af739d277f",
    "delta-mod-root": "dee1061a0492f3d6902bbaaa",
    "delta-proxy-ios": "ebc0563fef5416434cf77983",
    "drip-client-apkmod": "406e3ffe342cbad249fff264",
    "drip-client-root": "bdf436cc9674fd00ed9ba59e",
    "drip-proxy-apkmod": "b27b0d2f654db673bb93e969",
    "drip-wire-android-ios": "b589d8bd992f6f514df42543",
    "elite-haxx-root": "bee6f528499946341626697c",
    "fluorite-magic-ios": "c27702ea6c05a93644326ac8",
    "g-box-dan-e-sing-certificate": "bdc0fd75514e07e95a6a0ddd",
    "haxx-chek-pro-root": "56e94dee9d2c15e2534c171c",
    "haxx-cker-pro-apkmod": "ba1153aafcb2580e4a7f1554",
    "hex-blade-root": "94e4c7fd002fd979b966885b",
    "hg-cheats-apkmod": "e0f018f1fc52999d51feef61",
    "hg-cheats-prime-proxy": "783dff1712119e53ecbe9a5f",
    "hg-proxy-apkmod": "1f87de1d02a5f3591d4c9145",
    "hiji-didi-kernel-root": "55999d8409d04bb867562450",
    "lunox-aimkill-pc": "502a5e1e1d4dc0021e21465e",
    "migul-ios-ipa-panel": "5504c514346f2c18df913a4a",
    "myth-panel-android-ios": "68998d3b1a70907f74c0bcbf",
    "pato-team-apkmod": "6bd50f95cdd3cbe15112a0e1",
    "pato-team-regedit": "51663ae7777dbc3374800d9d",
    "phantom-mod-android-ios": "3538d21ef7590a3aee5084a6",
    "prime-hook-apkmod": "f274e11e571cd08acf02c046",
    "rapid-core-root": "a3d273e12d66c8850316f401",
    "rezzx-mods-android-ios": "615ba2f5ad475bd9a3aad31f",
    "silent-cheats-apkmod": "59720e45ea704281b6b7c023",
    "silent-cheats-proxy": "d018e461f3b31505627ea243",
    "silent-cheats-root": "d1f74a9b3ba432b78f2c5931",
    "spider-mod-root": "86340d9b43572aef58dbc483",
    "titan-mod-root": "3bec8fe644424d82e6330628",
    "vexnex-ios-ipa": "d59e3e57c04673eb7f85eb1f",
    "vintage-external-ios": "9e18797e777b18aadf1dbb98",
    "void-abstral-rage-pc": "1a4b1fd0c9921ee4aa7b91e6",
    "vyrtx-wire-android-ios": "f9609b87d074892ba9b8da6d",
    "zenreg-external-ios": "c4e9bdcf4b73ced3ec4d385b",
    "zrex-panel-apkmod": "3bb3e49b78b2a0af79ab8041",
    "zyro-panel-android-ios": "98dc03a3ee3e9257e52a891d",
    "zytron-pro-root": "1f5c43077c21dadbdbc255c9"
},
    "alxitter": {
    "abcd-panel-apkmod": "4dd582d36fcf0fbf70e96cc7",
    "aim-hack-android-ios": "bc77d802c4ca3ff6d91bd106",
    "alpha-regedit-ios": "710b09cc49294008f3906014",
    "angry-mod-root": "51d8c4364e7291e2cb3e1122",
    "br-mods-apkmod": "805bae56d33d9aca2d4e2744",
    "br-mods-pc-panel": "228928ee116d8d9aa986d3c0",
    "br-mods-root": "71f61074380495e87c6c257e",
    "cheats-gpt-root": "6b031d509a2af92c68fe51d4",
    "delta-mod-root": "4ce9af5fadde48a31598c9bd",
    "delta-proxy-ios": "3586739cd24d36a063185b70",
    "drip-client-apkmod": "f5321583ac4f40ef481109ab",
    "drip-client-root": "7bc72c3d843b9de9c9e49729",
    "drip-proxy-apkmod": "f6de5b40a2297ca4cfb9094a",
    "drip-wire-android-ios": "a0f5a8f6593332fa96afb838",
    "elite-haxx-root": "e4ea346fc32600cb8924fccf",
    "fluorite-magic-ios": "5a161dd3a29f56873c9d255f",
    "g-box-dan-e-sing-certificate": "8af18128858841f400084b62",
    "haxx-chek-pro-root": "4081d453c8828d7f7da54a6b",
    "haxx-cker-pro-apkmod": "00e114d3f5b371efb011296b",
    "hex-blade-root": "17872aa85d3d328c49760fdc",
    "hg-cheats-apkmod": "9c2a825467eed7a870badf06",
    "hg-cheats-prime-proxy": "1d76778c02573e283fc1af34",
    "hg-proxy-apkmod": "84f73ff27ab36b9e8b6fcc6e",
    "hiji-didi-kernel-root": "f882465fb52c9c43fb8cba6b",
    "lunox-aimkill-pc": "c39eb5570d08d663a9a94dc1",
    "migul-ios-ipa-panel": "0926acc3a2875477e7acd8e1",
    "myth-panel-android-ios": "93aec10a6e05938691703b78",
    "pato-team-apkmod": "06ab248c3b820bd050f5148e",
    "pato-team-regedit": "b77456e4800ac77010ab44be",
    "phantom-mod-android-ios": "34f88295461277212b970175",
    "prime-hook-apkmod": "18235d811c42fc2d5414db4d",
    "rapid-core-root": "ddde4fba9100790e56b0968a",
    "rezzx-mods-android-ios": "5b9264f00a36f93ca1555840",
    "silent-cheats-apkmod": "62d743a811b3eb8ca44b6b8c",
    "silent-cheats-proxy": "0b835a6a0b54f44eb1efb720",
    "silent-cheats-root": "534795dadbc969be92c97796",
    "spider-mod-root": "1003f11c8b202f002e7abcb8",
    "titan-mod-root": "88ac262fd9abd393156db8bf",
    "vexnex-ios-ipa": "d161cfba548a554664dab0a0",
    "vintage-external-ios": "744a5793d64c6577ed0b0d9f",
    "void-abstral-rage-pc": "fb3b20f104303a9d07f29f79",
    "vyrtx-wire-android-ios": "b61921263e5b75c22d877f52",
    "zenreg-external-ios": "eb1f394ca3ca0cd0b6237840",
    "zrex-panel-apkmod": "d309ff0c89a522002dd8f1fa",
    "zyro-panel-android-ios": "7ab4bdca8244fb66b7c3f962",
    "zytron-pro-root": "e6e1005c3a1782704bd8878a"
},
}
# Short names used in Drip announcements that differ from the storefront title.
PRODUCT_ALIASES = {
    "rezz": "rezzx-mods-android-ios",
    "rezzx": "rezzx-mods-android-ios",
}


def load_mapping(raw: str) -> dict[str, dict[str, str]]:
    if not raw.strip():
        return {}
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("PRODUCT_LINK_MAP_JSON must be a JSON object")
    return value


def _slug(value: str) -> str:
    value = value.casefold().replace("&", " dan ")
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value)).strip("-")


def resolve_product_link(text: str, mapping: dict[str, dict[str, str]], target: str) -> str | None:
    normalized = text.casefold()
    # Prefer manually verified exact mappings when available.
    for product_key, destinations in mapping.items():
        if product_key.casefold() in normalized:
            candidate = destinations.get(target)
            if candidate and _is_safe_store_url(candidate):
                return candidate

    # Otherwise use the exact product slug and ID published by each storefront router.
    known_ids = PRODUCT_IDS.get(target, {})
    text_slug = _slug(text)
    for alias, product_slug in PRODUCT_ALIASES.items():
        if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", normalized):
            if product_slug in known_ids:
                return _product_url(target, product_slug, known_ids[product_slug])
    for product_slug, product_id in known_ids.items():
        product_words = product_slug.replace("-", " ")
        if re.search(rf"(?<![a-z0-9]){re.escape(product_words)}(?![a-z0-9])", normalized):
            return _product_url(target, product_slug, product_id)
    return None


def _product_url(target: str, slug: str, product_id: str) -> str:
    domain = "al-store.biz.id" if target == "al_store" else "alxitter.web.id"
    return f"https://{domain}/produk/{product_id}/{slug.replace('-', '_')}/"


def rewrite_all_links(text: str) -> str:
    # Never expose source/vendor URLs. Replace them with the two storefronts;
    # product-specific verified links are appended by the caller.
    had_url = bool(URL_PATTERN.search(text))
    cleaned = URL_PATTERN.sub("", text)
    for brand in (r"DripClientOfficial", r"Drip", r"Guru\s*Gaming", r"GuruGaming"):
        cleaned = re.sub(brand, "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", cleaned).strip()
    if had_url:
        cleaned += "\n\n🌐 Kunjungi toko:\nhttps://al-store.biz.id\nhttps://alxitter.web.id"
    return cleaned.strip()


def _is_safe_store_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and parsed.netloc in {
        "al-store.biz.id", "www.al-store.biz.id", "alxitter.web.id", "www.alxitter.web.id"
    }
