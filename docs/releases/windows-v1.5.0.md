## Evidence Desk

- Audit every catalogued file in one action or verify a selection. The Windows dashboard reports verified, modified, missing, and unreadable files. Rechecking a file preserves its original SHA-256 and size.
- Export the complete catalog as CSV or JSON with the baseline fingerprint, byte count, integrity result, and last check time. Windows reports include the local path. Previous catalogs open directly.
- In the browser Evidence Desk, reselect multiple files to check them in a single batch. The report identifies omitted files and the last known status of each record. Browser hashing reads recordings in chunks.

Install the Windows x64 package and open **Evidence Desk**. To use the browser desk from the source archive, run `npm ci` and `npm run dev` in `frontend`, open the local URL, and select **Recordings and Evidence Desk**.
