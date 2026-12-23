# When `pip install` fails (Error 10054 / PyPI blocked)

Your error means Python cannot download packages from `files.pythonhosted.org` (firewall, proxy, or unstable network).

## Option A — Minimal install (no Streamlit, demo mode works)

```powershell
cd path\to\shop-bill-reader
.\.venv\Scripts\activate
pip install -r requirements-minimal.txt
```

Then use the **CLI** (no browser):

```powershell
python scripts\generate_dmart_dataset.py --count 10
python cli.py batch data\dmart\images --mock
python cli.py eval-dmart
python cli.py single data\dmart\images\dmart-03-wrong-total.png --mock
```

Excel output: `output\bills.xlsx`

## Option B — Retry pip with longer timeout

```powershell
python -m pip install --upgrade pip
pip install --default-timeout=120 -r requirements.txt
```

## Option C — Trusted hosts (some corporate SSL inspectors)

```powershell
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements-minimal.txt
```

## Option D — Different network

Phone hotspot or home network, then:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

## Option E — Offline wheels (two-machine)

On a PC **with** internet:

```powershell
mkdir wheels
pip download -r requirements.txt -d wheels
```

Copy the `wheels` folder to this machine, then:

```powershell
pip install --no-index --find-links=wheels -r requirements.txt
```

## Option F — Corporate PyPI mirror

If your IT provides an internal index:

```powershell
pip install -r requirements-minimal.txt -i https://YOUR-INTERNAL-PIP/simple
```

## Proxy (if IT gave you one)

```powershell
$env:HTTP_PROXY = "http://user:pass@proxy:8080"
$env:HTTPS_PROXY = "http://user:pass@proxy:8080"
pip install -r requirements-minimal.txt
```

## What works without any pip install?

If **even minimal** pip fails, you only need packages already on the machine. Check:

```powershell
python -c "import pydantic, PIL, openpyxl; print('OK')"
```

If that prints `OK`, you can run mock batch immediately without installing anything new.