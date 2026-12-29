# DISSECT

**AI-driven malware deobfuscation and semantic reconstruction for Python**

Someone sends you a Python script that looks like a jumble of letters and numbers. Does it just print a message, or could it read files or send data somewhere? DISSECT helps you investigate by reading the script without running it in the Analyze screen.

Developers sometimes make code hard to read on purpose. This is called *obfuscation*. DISSECT tries to undo some of those changes and explain what the code appears to do. A warning is a reason to investigate. A clean result cannot prove a file is safe.

## What happens when you click Analyze Code?

1. **Read the code.** DISSECT identifies names, strings and instructions. It builds a tree showing which instructions belong together.
2. **Look for hidden meaning.** It checks for misleading names, concealed text and unusual patterns. For example, it can recognize that two fixed pieces of text form one message.
3. **Reconstruct a readable version.** The standard setup uses rules. The research code also supports a trained CodeT5+ model. Neither method can reliably recover the author's original names or intent.
4. **Explain the evidence.** DISSECT looks for actions such as reading files or contacting a server. It reports possible risks and supporting clues. An action appearing in the code does not prove it happened.

## Run it on your computer

Use **Python 3.12** and **Node.js 24** with npm. No GPU, API key or trained model is needed for the standard setup. The first installation needs internet access.

- Install [Python](https://www.python.org/downloads/) and [Node.js](https://nodejs.org/). On Windows, enable the Python PATH option during setup if offered.
- Download the repository ZIP and extract it. Open the folder containing this README and requirements-local.txt. On Windows, right-click inside that folder and choose **Open in Terminal**.
- Use two terminals in that same folder. The first runs the analysis service. The second runs the website. Leave both open.

### 1. Start the analysis service

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-local.txt
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

Open [the health check](http://127.0.0.1:8001/health). Look for “healthy” before continuing.

### 2. Start the website

In the second terminal on any system, run

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open the Local address printed in the terminal, usually [http://127.0.0.1:5173](http://127.0.0.1:5173). To stop the app, press Ctrl+C in each terminal.

### 3. Try a harmless example

Choose **Analyze → Paste Code**, paste this example and click **Analyze Code**.

```python
a = "Hello, " + "world!"
print(a)
```

The script joins two pieces of text and would print a greeting. Look for the string and the print call in the analysis. The page shows a report, so you should not expect a console printing the greeting. Compare the original with the reconstruction. Open **History** to revisit a scan.

## Privacy and limits

- Keep both services on your own computer. The app stores history and folder paths in `dissect.db` and can save reports under `reports/`. These may contain sensitive code.
- **Monitor** watches a folder you select. Try a dedicated folder of harmless examples. Avoid personal folders and cloud drives.
- External AI explanations are disabled by default. Leave them off for private code. Enabling an external provider may send data outside your computer.
- DISSECT analyzes Python source. It cannot reliably interpret encrypted or runtime-only behavior. Never run suspicious files or reconstructed code to check a result.
- The separate research evaluation tools can execute programs for comparison. Use only trusted, generated examples in an isolated environment.

## If something goes wrong

| Symptom | What to check |
| --- | --- |
| Python or npm is missing | Restart your terminal after installation. Check the versions with `python --version` and `node --version`. |
| PowerShell blocks npm | Use `npm.cmd ci` and `npm.cmd run dev -- --host 127.0.0.1`. |
| The page opens but analysis fails | Check the health link above. Keep the first terminal running on port 8001. |
| A Python module is missing | Repeat the pip command above with the same virtual environment used to start the service. |
| Files are missing or empty | Extract a complete local copy outside synced folders. Confirm that files have downloaded before copying them. |

## For developers

The FastAPI service lives in `backend/app/`, the React interface in `frontend/src/` and the experiment scripts in `scripts/`. See the [interactive API documentation](http://127.0.0.1:8001/docs) while the service is running.

To run the tests, open a terminal in the project root. On Windows, use the commands below. On macOS or Linux replace `.\\.venv\\Scripts\\python.exe` with `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe scripts/generate_dataset.py --seed 42
.\.venv\Scripts\python.exe -m pytest -q
```

Generation writes 400 variants from 100 benign programs. The training, validation and test sets contain 280, 60 and 60 examples respectively. Generate them before testing because some tests check those files. For a production build of the interface, run `npm run build` inside `frontend/`.

### Optional machine learning research

Install `requirements.txt` instead of `requirements-local.txt` for PyTorch and Transformers. See `scripts/train.py` for training and `scripts/evaluate.py` for evaluation. The original fine-tuned weights are unavailable. Installing these packages alone does not reproduce the trained system. Training can require a large model download, substantial memory and considerable time.
