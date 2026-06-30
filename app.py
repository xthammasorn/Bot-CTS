from playwright.sync_api import sync_playwright
from pathlib import Path
import pandas as pd

# ==========================================
# READ EXCEL
# ==========================================
df = pd.read_excel("siteจับตัวเลข.xlsx")

TARGETS = (
    df.iloc[1:, 1]
    .dropna()
    .astype(str)
    .tolist()
)

COUNT_DATE_1 = pd.to_datetime(df.iloc[1, 3]).strftime("%d/%m/%Y")
COUNT_DATE_2 = pd.to_datetime(df.iloc[1, 4]).strftime("%d/%m/%Y")

DATE_CONFIGS = [
    {"label": "date1", "date": COUNT_DATE_1},
    {"label": "date2", "date": COUNT_DATE_2},
]

print("Targets:", TARGETS)

# ==========================================
# CONFIG
# ==========================================
BASE_DOWNLOAD_DIR = Path("downloads")
BASE_DOWNLOAD_DIR.mkdir(exist_ok=True)

TIMEOUT_MS = 3_600_000
DOWNLOAD_TIMEOUT = 1_800_000

# ==========================================
# MAIN
# ==========================================
def run():

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False,
            args=["--disable-dev-shm-usage"]
        )

        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        page.set_default_timeout(TIMEOUT_MS)
        page.set_default_navigation_timeout(TIMEOUT_MS)

        page.on("download", lambda d: print("DOWNLOAD:", d.url))

        # ==========================================
        # LOGIN
        # ==========================================
        print("=== LOGIN ===")

        page.goto("https://7portal.cpall.co.th/CTSWEB/login.jsp")

        page.fill("#j_username", "anuchatsin")
        page.fill("#j_password", "Pookjim@060418")
        page.click("#loginBtn")

        page.wait_for_load_state()
        print("Login สำเร็จ")

        # ==========================================
        # LOOP DATE
        # ==========================================
        for date_cfg in DATE_CONFIGS:

            label = date_cfg["label"]
            count_date = date_cfg["date"]

            print(f"\n===== {label} : {count_date} =====")

            dl_dir = BASE_DOWNLOAD_DIR / label
            dl_dir.mkdir(exist_ok=True)

            downloaded = []
            failed = []

            # ไปหน้า report
            page.goto("https://7portal.cpall.co.th/CTSWEB/report/gotoReportList.do")
            page.get_by_text("CTS-RPT04").click()
            page.get_by_text("เลือก").click()
            page.wait_for_timeout(3000)

            frame = page.frame(name="add_plan")
            if frame is None:
                print("❌ ไม่เจอ frame")
                continue

            frame.locator("#status4Sch").select_option("IN")
            frame.locator("#countDate4Sch").fill(count_date)
            frame.locator("#countDate4Sch").press("Tab")

            try:
                frame.evaluate("doProcess('search')")
            except:
                frame.locator("a[title='ค้นหา']").click()

            page.wait_for_timeout(5000)

            rows = frame.locator("#Item tbody tr")
            total = rows.count()

            print("Rows:", total)

            for i in range(total):

                row = rows.nth(i)

                try:
                    text = row.inner_text()
                except:
                    continue

                target_match = None
                for t in TARGETS:
                    if t in text:
                        target_match = t
                        break

                if not target_match:
                    continue

                # ✅ กันโหลดซ้ำในรอบเดียว
                if target_match in downloaded:
                    continue

                print("Found:", target_match)

                try:
                    row.locator("a[title='เลือก']").click()
                except Exception as e:
                    print("click error:", e)
                    continue

                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(8000)

                page.locator("#reportType").select_option("xls")

                filename = target_match.replace("/", "_") + ".xls"
                save_path = dl_dir / filename

                # ✅ ถ้ามีไฟล์อยู่แล้ว → ข้าม
                if save_path.exists():
                    print("ไฟล์มีแล้ว ข้าม:", filename)
                    downloaded.append(target_match)
                    continue

                try:
                    print("เริ่มโหลด...")

                    with page.expect_download(timeout=DOWNLOAD_TIMEOUT) as d:

                        page.locator("text=เรียกดู").click(force=True)

                        try:
                            page.locator(".blockUI.blockMsg.blockPage").wait_for(
                                state="hidden",
                                timeout=900000
                            )
                        except:
                            pass

                    download = d.value
                    download.save_as(str(save_path))

                    print("✅ โหลดสำเร็จ:", save_path)

                    downloaded.append(target_match)

                except Exception as e:
                    print("❌ download error:", e)
                    failed.append(target_match)

                # ✅ กลับหน้า list
                page.goto("https://7portal.cpall.co.th/CTSWEB/report/gotoReportList.do")
                page.get_by_text("CTS-RPT04").click()
                page.get_by_text("เลือก").click()
                page.wait_for_timeout(3000)

                frame = page.frame(name="add_plan")
                if frame is None:
                    break

                frame.locator("#status4Sch").select_option("IN")
                frame.locator("#countDate4Sch").fill(count_date)
                frame.locator("#countDate4Sch").press("Tab")

                try:
                    frame.evaluate("doProcess('search')")
                except:
                    frame.locator("a[title='ค้นหา']").click()

                page.wait_for_timeout(5000)
                rows = frame.locator("#Item tbody tr")

            print("\n===== RESULT =====")
            print("✅ success:", downloaded)
            print("❌ fail:", failed)

        print("\n=== DONE ===")
        input("Press Enter to close...")
        browser.close()

# ==========================================
if __name__ == "__main__":
    run()