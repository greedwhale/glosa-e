<p align="center">
  <a href="https://www.glosa-e.com/"><img src="web/marca/glosa-e.svg" alt="Glosa-e" width="228"></a>
</p>

# Glosa-e · Electronic invoice validator

[Español](README.md) · **English**

[Changelog and English summary](CHANGELOG.md) · [Version policy (Spanish)](VERSIONES.md)

**What your invoice says and what Glosa-e could not check.**

Glosa-e reads **UBL, CII, Facturae and EDIFACT** invoices. It explains
errors in Spanish, shows the value it found and identifies the rule it
applied. Run it from the command line or in your browser, where the
invoice stays on your device.

**[Try the English UBL pilot](https://www.glosa-e.com/en)** ·
[Full validator in Spanish](https://www.glosa-e.com/) · [Examples](ejemplos/) ·
[Technical reference (Spanish)](REFERENCIA.md) · [Test bench (Spanish)](https://www.glosa-e.com/banco)

[![Tests on main](https://github.com/greedwhale/glosa-e/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/greedwhale/glosa-e/actions/workflows/pruebas.yml)
&nbsp; [Python ≥ 3.10](pyproject.toml) · [AGPL-3.0-only](LICENSE)

The English pilot accepts one UBL invoice at a time. It translates three
findings from [its sample invoice](ejemplos/f-0006.xml). Other findings and
command-line reports are in Spanish. The language does not determine the
country or change which checks run.

## Where did the extra cent come from?

A UBL invoice declares a total of €100.00 for its lines. Its only line
has a net amount of €100.01. Glosa-e flags the difference under
[EN 16931 rule BR-CO-10](https://www.glosa-e.com/en/errors/BR-CO-10).

| Check | [Original](ejemplos/caso-ubl-cuadre-error.xml) | [Corrected](ejemplos/caso-ubl-cuadre-corregido.xml) |
|---|---:|---:|
| Unit price for a quantity of one | €100.01 | €100.00 |
| Line net amount | €100.01 | €100.00 |
| Declared sum of line net amounts | €100.00 | €100.00 |
| Difference | **€0.01** | **€0.00** |
| Exit code | `1` | `0` |

The second XML file sets both the unit price and the line net amount to
€100.00. The difference alone cannot tell you which value is wrong.
Check the price against the purchase order before changing a real invoice.

The [developer guide](https://www.glosa-e.com/en/developers) uses a different
invoice, `f-0006.xml`, with two errors, BR-CO-10 and BR-S-08.

## Run the example

With Git and Python 3.10 or later, clone the repository and create a virtual
environment. You can use `py` on Windows or `python3` on Linux and macOS.

```sh
git clone https://github.com/greedwhale/glosa-e.git
cd glosa-e
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in PowerShell
or `. .venv/bin/activate` on Linux and macOS. Install the project and run
each case separately from the repository root.

```sh
python -m pip install -e .
python -m validador ejemplos/caso-ubl-cuadre-error.xml
```

The first validation exits with code `1`. Look for `BR-CO-10` in the report.
Then check the corrected invoice.

```sh
python -m validador ejemplos/caso-ubl-cuadre-corregido.xml
```

Exit code `0` means the checks that ran found no errors. You may still see
warnings or notes. The installed command `factura-e` is equivalent to
`python -m validador`. Run `python -m validador --help` for the available options.

## What Glosa-e checks

The report distinguishes checks that ran, checks that could not run and
checks that do not apply. Recognising a format or reading a profile ID
does not establish compliance with every rule in that profile.

| Document | Examples of checks | Implementation |
|---|---|---|
| UBL and CII | Required fields, line totals and VAT breakdown under EN 16931 rules | [Rules](validador/en16931.py) · [VAT](validador/iva.py) |
| Facturae | Amounts, taxes and batch totals | [Facturae](validador/facturae.py) |
| EDIFACT | Message structure, segments and counts | [EDIFACT](validador/edifact.py) |
| Facturae and its UBL copy | Differences between fields that can be compared | [Comparison](validador/copia_fiel.py) |

**Country and profile.** Glosa-e distinguishes European rules from
national checks. For Spain, it includes [selected checks for the public
e-invoicing system](validador/solucion_publica.py). The result does not
guarantee acceptance by a recipient or platform.

**Schemas and signatures.** A local checkout may have different resources
from the browser. Check the report to see whether Glosa-e ran XSD validation
and checked the signature, certificate chain and revocation status.
See [command-line configuration (Spanish)](REFERENCIA.md#cómo-se-usa).

## From invoice to report

1. [Identification](validador/formato.py) detects the document type and version.
2. [Validation](validador/factura.py) selects the applicable checks.
3. [Reporting](validador/incidencias.py) collects errors, warnings and notes.

The browser runs the Python engine through Pyodide. Read about
[browser downloads and measurements (Spanish)](web/LEEME.md).

## Testing and contributing

To reproduce the [continuous integration environment](.github/workflows/pruebas.yml),
use a clean Python 3.14.6 virtual environment at the repository root.

```sh
python -m pip install --no-deps -r requisitos-pruebas.txt
python -m pip check
python -m pytest -q -rs
```

The summary lists tests skipped because local resources are missing.
See the [reference run for 730a62a](https://github.com/greedwhale/glosa-e/actions/runs/52966506479/job/163991784339)
or review [past problems and fixes (Spanish)](HALLAZGOS.md).

If you find a discrepancy, include the format, version, rule, expected
result and steps to reproduce it. Use a synthetic example.
**Keep real invoices, personal or banking details, certificates and keys
out of [public issues](https://github.com/greedwhale/glosa-e/issues).**

[Contributing](CONTRIBUTING.md) · [Report a vulnerability](SECURITY.md) ·
[Code of conduct](CODE_OF_CONDUCT.md)

[Sources (Spanish)](REFERENCIA.md#fuentes) · [Code licence](LICENSE)
