# סרטון הסבר — רווחים כלואים

מבנה: `scenes.py` (קריינות + גרפיקה לכל סצנה, `{cN}` = רגע תחילת משפט N) → `build.py`:
1. `tts` — קריינות עברית (facebook/mms-tts-heb, קוד פתוח) לכל משפט, עם הפסקות בפסיקים; תזמון מדויק.
2. `html` — סצנות מונפשות; כל אלמנט מופיע ב-`animation-delay` של המשפט שמזכיר אותו.
3. `render` — צילום פריים-אחר-פריים (25fps, 1920×1080, 4 תהליכים) דרך Playwright.
4. `encode` — ffmpeg: H.264 + AAC.

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu && pip install transformers scipy
HF_HUB_DISABLE_XET=1 python build.py all explainer.mp4
```
להחלפת קול (למשל Azure Neural): להחליף את `tts_all()` בקריאת TTS אחרת — שאר הצינור מסתנכרן לאורך הקול אוטומטית.
