# Gold Standard Service Hub for Codex

This branch opens the December 2 production browser app, version 29.8.90 revision 80, in a development workspace. It retrieves individual files from the Gold Standard website and verifies each file against the pinned SHA-256 digest. The public marketing pages, ads, optional acquisition trackers, and promotional videos are excluded. The 27 in-app guides and their English and Spanish captions are included. Private Worker and Supabase server implementations remain in their original systems.

## Start

Select this branch and run the following command in the repository.

```sh
python3 setup_app.py
```

Setup requires Python 3.9+, curl, Git, and HTTPS access to goldstandardservicehub.com. In Codex Cloud you can run the command during environment setup. Once prepared, source inspection, edits, and the local preview work offline. Repeating setup in the same working copy preserves edits.

## Preview and edit

Run `python3 preview.py` and visit <http://127.0.0.1:8000/app>. Edit the readable files under `app/`. The preview loads those files directly, including local changes. Use fixtures or a test backend for workflows that save records or affect billing. The production frontend's public connection settings are preserved.

The generated app has a local Git baseline. Run `python3 save_changes.py` after editing to record your changes in `app-changes.patch` in the outer repository. Run `git -C app add -- path/to/new-file` first for any newly created file you want in the patch. Review the patch before publishing it. Setup applies an existing patch in a fresh checkout after verifying the baseline. Deployments use the separate production release process.
