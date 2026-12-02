# Gold Standard Service Hub

Run `python3 setup_app.py` if the app sources have not been loaded in this checkout. The verified browser app lives in `app/`. Edit the readable source files at the top level of that directory. Run `python3 preview.py` for the local preview. After editing, run `python3 save_changes.py` so the outer repository shows the patch for review. For deliberately added files, stage those specific paths in the inner app repository before saving the patch. The website backend runs separately.
