#!/usr/bin/env python3
"""
Pinterest Image Scraper - Anti-Doublons
Télécharge les 100 premières images UNIQUES d'une recherche Pinterest
"""
"""
Pinterest Image Scraper
Télécharge les 100 premières images d'une recherche Pinterest
"""
"""
Dep: pip install playwright httpx
python -m playwright install chromium
Usage: # 100 images (défaut)
python pinterest_scraper.py "chats mignons"

# Nombre personnalisé
python pinterest_scraper.py "interior design" -n 50

# Avec dossier personnalisé
python pinterest_scraper.py "art abstrait" -n 100 -o mes_images 


# Strict (évite même les recadrages similaires)
python pinterest_scraper.py "nature" --threshold 5

# Normal (défaut, recommandé)
python pinterest_scraper.py "nature" --threshold 8

# Permissif (garde les variantes légèrement différentes)
python pinterest_scraper.py "nature" --threshold 12
"""
#!/usr/bin/env python3
"""
Pinterest Image Scraper - Anti-Doublons Perceptuel (pHash)
Compare le CONTENU VISUEL des images pour eliminer les vrais doublons
"""
 
import asyncio, os, re, sys, hashlib, argparse, urllib.parse, time
from pathlib import Path
from io import BytesIO
 
 
def install_deps():
    import subprocess
    for dep in [("playwright", "playwright"), ("httpx", "httpx"),
                ("PIL", "Pillow"), ("imagehash", "imagehash")]:
        module, package = dep
        try:
            __import__(module)
        except ImportError:
            print(f"[+] Installation de {package}...")
            subprocess.run([sys.executable, "-m", "pip", "install", package,
                            "--break-system-packages", "-q"], check=True)
    try:
        subprocess.run([sys.executable, "-m", "playwright", "install",
                        "chromium", "--with-deps"], capture_output=True, check=True)
    except Exception:
        pass
 
 
# ─────────────────────────────────────────────────────────
# PERCEPTUAL HASH
# ─────────────────────────────────────────────────────────
 
def perceptual_hash(image_bytes: bytes):
    """
    Calcule le hash perceptuel d'une image.
    Deux images visuellement identiques (meme si compression differente)
    auront des hashs tres proches (distance < 10).
    """
    import imagehash
    from PIL import Image
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    return imagehash.phash(img)   # 64-bit perceptual hash
 
 
def is_duplicate(new_hash, seen_hashes: list, threshold: int = 8) -> bool:
    """
    Retourne True si l'image est un doublon visuel.
    threshold=8 : tolere les petites differences de compression/recadrage.
    """
    for h in seen_hashes:
        if abs(new_hash - h) <= threshold:
            return True
    return False
 
 
# ─────────────────────────────────────────────────────────
# URL HELPERS
# ─────────────────────────────────────────────────────────
 
def normalize_url(url: str):
    if not url or 'pinimg.com' not in url:
        return None
    url = url.split('?')[0].split('#')[0]
    # Toutes les variantes -> 736x (meilleure resolution disponible)
    url = re.sub(r'/\d+x\d*/', '/736x/', url)
    url = re.sub(r'/\d+x/', '/736x/', url)
    # Ignorer avatars et icones
    if any(x in url for x in ['avatars', 'favicon', 'user_account', 'profile', '30x', '60x']):
        return None
    return url
 
 
def canonical_id(url: str) -> str:
    """Extrait le chemin unique sans la taille."""
    m = re.search(r'/\d+x\d*/(.+?)(?:\.\w+)?$', url)
    return m.group(1) if m else url
 
 
def get_ext(url: str) -> str:
    u = url.split('?')[0].lower()
    for e in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
        if u.endswith(e): return e
    return '.jpg'
 
 
def bar(n, total, w=22):
    f = int(w * n / total)
    return f"[{'#'*f}{'.'*(w-f)}] {int(100*n/total):3d}%"
 
 
# ─────────────────────────────────────────────────────────
# SCRAPER
# ─────────────────────────────────────────────────────────
 
async def scrape_pinterest(query: str, max_images: int = 100,
                           output_dir: str = None, phash_threshold: int = 8):
    from playwright.async_api import async_playwright
    import httpx
 
    if output_dir is None:
        safe = re.sub(r'[^\w\s-]', '', query).strip().replace(' ', '_')
        output_dir = f"pinterest_{safe}"
    Path(output_dir).mkdir(parents=True, exist_ok=True)
 
    print(f"\n{'='*56}")
    print(f"  Recherche  : {query}")
    print(f"  Dossier    : {output_dir}/")
    print(f"  Objectif   : {max_images} images visuellement uniques")
    print(f"  Mode dedup : pHash perceptuel (seuil={phash_threshold})")
    print(f"{'='*56}\n")
 
    # ── PHASE 1 : collecter les URLs ──────────────────────
    seen_ids = {}   # canonical_id -> url
 
    async with async_playwright() as p:
        print("[->] Lancement du navigateur headless...")
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox","--disable-setuid-sandbox",
                  "--disable-dev-shm-usage","--disable-gpu"]
        )
        ctx = await browser.new_context(
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/124.0.0.0 Safari/537.36"),
            viewport={"width": 1920, "height": 1080},
            locale="fr-FR",
        )
        page = await ctx.new_page()
        await page.route("**/*.{woff,woff2,ttf}", lambda r: r.abort())
 
        search_url = ("https://www.pinterest.com/search/pins/"
                      f"?q={urllib.parse.quote(query)}&rs=typed")
        print(f"[->] Chargement de Pinterest...")
        try:
            await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"[!] Erreur : {e}")
            await browser.close()
            return 0
 
        await page.wait_for_timeout(3000)
 
        # Accepter cookies si necessaire
        for selector in ["button:has-text('Accept')", "button:has-text('Accepter')",
                         "[data-test-id='cookie-consent-button']"]:
            try:
                btn = page.locator(selector)
                if await btn.count() > 0:
                    await btn.first.click()
                    await page.wait_for_timeout(800)
                    break
            except Exception:
                pass
 
        print("[->] Scroll et collecte des URLs...\n")
        stale = 0
        for scroll_n in range(60):
            # Extraire toutes les URLs d'images de la page
            raw = await page.evaluate("""() => {
                const s = new Set();
                document.querySelectorAll('img').forEach(img => {
                    [img.src, ...(img.srcset||'').split(',').map(x=>x.trim().split(' ')[0])]
                    .forEach(u => { if(u && u.includes('pinimg.com')) s.add(u); });
                });
                return [...s];
            }""")
 
            before = len(seen_ids)
            for u in raw:
                n = normalize_url(u)
                if n:
                    cid = canonical_id(n)
                    if cid not in seen_ids:
                        seen_ids[cid] = n
 
            gained = len(seen_ids) - before
            stale  = 0 if gained > 0 else stale + 1
 
            needed = max_images + 30   # buffer pour les doublons visuels
            print(f"  scroll {scroll_n+1:2d} | +{gained:3d} URLs | "
                  f"total unique URL : {len(seen_ids):4d}    ", end='\r')
 
            if len(seen_ids) >= needed or stale >= 6:
                break
 
            await page.evaluate("window.scrollBy(0, window.innerHeight * 2.5)")
            await page.wait_for_timeout(1700)
 
        print(f"\n\n[OK] {len(seen_ids)} URLs uniques collectees\n")
        await browser.close()
 
    # ── PHASE 2 : telecharger + dedup perceptuel ─────────
    urls = list(seen_ids.values())
    downloaded = 0
    dup_phash  = 0
    dup_md5    = 0
    errors     = 0
 
    seen_phashes = []          # liste de pHash objects
    seen_md5s    = set()       # fallback MD5
 
    print(f"[->] Telechargement avec deduplication perceptuelle...\n")
 
    async with httpx.AsyncClient(
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                 "Referer": "https://www.pinterest.com/"},
        follow_redirects=True,
    ) as client:
        for img_url in urls:
            if downloaded >= max_images:
                break
            try:
                resp = await client.get(img_url)
                if resp.status_code != 200 or len(resp.content) < 4000:
                    errors += 1
                    continue
 
                data = resp.content
 
                # 1) MD5 rapide (doublons byte-for-byte)
                md5 = hashlib.md5(data).hexdigest()
                if md5 in seen_md5s:
                    dup_md5 += 1
                    continue
                seen_md5s.add(md5)
 
                # 2) pHash perceptuel (doublons visuels)
                try:
                    ph = perceptual_hash(data)
                    if is_duplicate(ph, seen_phashes, phash_threshold):
                        dup_phash += 1
                        continue
                    seen_phashes.append(ph)
                except Exception:
                    pass   # image corrompue -> on passe
 
                # Sauvegarder
                downloaded += 1
                ext       = get_ext(img_url)
                timestamp = int(time.time() * 1000)   # millisecondes
                filename  = f"pin_{timestamp}{ext}"
                path      = os.path.join(output_dir, filename)
                with open(path, "wb") as f:
                    f.write(data)
 
                kb = len(data) // 1024
                print(f"  {bar(downloaded, max_images)} "
                      f"{downloaded:3d}/{max_images} | "
                      f"OK {filename} ({kb} KB)    ")
 
            except Exception as e:
                errors += 1
                print(f"  [!] {str(e)[:65]}")
 
            if downloaded % 10 == 0:
                await asyncio.sleep(0.25)
 
    total_dupes = dup_md5 + dup_phash
    print(f"\n{'='*56}")
    print(f"  TERMINE")
    print(f"  Images sauvegardees          : {downloaded}")
    print(f"  Doublons bytes (MD5)         : {dup_md5}")
    print(f"  Doublons visuels (pHash)     : {dup_phash}")
    print(f"  Total doublons elimines      : {total_dupes}")
    print(f"  Erreurs                      : {errors}")
    print(f"  Dossier : {os.path.abspath(output_dir)}/")
    print(f"{'='*56}\n")
    return downloaded
 
 
# ─────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────
 
def main():
    p = argparse.ArgumentParser(
        description="Pinterest Scraper - Anti-Doublons Perceptuel",
        epilog=("Exemples:\n"
                "  python pinterest_scraper.py \"chats mignons\"\n"
                "  python pinterest_scraper.py \"interior design\" -n 50\n"
                "  python pinterest_scraper.py \"art\" -n 100 --threshold 5\n"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("query")
    p.add_argument("-n","--number",   type=int, default=100)
    p.add_argument("-o","--output",   default=None)
    p.add_argument("--threshold",     type=int, default=8,
                   help="Sensibilite pHash 0-20 (defaut 8). "
                        "Plus petit = plus strict.")
    args = p.parse_args()
 
    print("\n==============================================")
    print("  PINTEREST SCRAPER - Anti-Doublons pHash")
    print("==============================================\n")
 
    print("[->] Verification des dependances...")
    install_deps()
 
    asyncio.run(scrape_pinterest(
        query=args.query,
        max_images=args.number,
        output_dir=args.output,
        phash_threshold=args.threshold,
    ))
 
 
if __name__ == "__main__":
    main()