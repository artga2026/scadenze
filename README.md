# Scadenze — vencimientos de boletas sin cuenta

Un CSV local con tus boletas y nada más: sin cuenta, sin nube, sin claves.
Scadenze ordena por vencimiento, marca con semáforo lo vencido y lo que
vence en ≤3 días, avisa si un vencimiento cae fuera de tu ventana de pago
(por ejemplo, si cobrás el 10 y solo podés pagar del 1 al 15) y exporta un
`.ics` con alarma 3 días antes para tu calendario. Python 3.9+, solo
biblioteca estándar, cero dependencias. Tus datos nunca salen de tu máquina.

## Uso

```csv
nombre;monto;vencimiento;pagada
Luz Ejemplo;85,40;20/12/2026;no
Gas Ejemplo;137,20;10/12/2026;no
Internet Ejemplo;29,99;05/12/2026;si
Seguro Ejemplo;1.050,00;2027-01-15;no
Telefono Ejemplo;19,99;19/12/2026;
```

Montos europeos (`242,54`, `1.234,56`), fechas `DD/MM/YYYY` o ISO,
delimitador `;` o `,` (con `,` poné el monto entre comillas: `"242,54"`),
columna `pagada` opcional (`si`/`no`). Encabezados también en inglés e
italiano (`name,amount,due,paid` / `nome,importo,scadenza,pagata`).

```bash
pip install .            # o sin instalar: PYTHONPATH=src python3 -m scadenze ...
scadenze examples/boletas.csv --hoy 2026-12-17 --ventana 1-15
scadenze boletas.csv --json
scadenze boletas.csv --ics vencimientos.ics
```

Salida del ejemplo:

```markdown
# Scadenze — vencimientos al 2026-12-17

Ventana de pago: dias 1-15 de cada mes.

| | Boleta | Monto | Vencimiento | Estado |
|---|---|---:|---|---|
| ✅ | Internet Ejemplo | 29,99 | 2026-12-05 | pagada |
| 🔴 | Gas Ejemplo | 137,20 | 2026-12-10 | 7 dia(s) de atraso |
| 🟡 | Telefono Ejemplo | 19,99 | 2026-12-19 | en 2 dia(s) ⚠️ vence el dia 19, fuera de tu ventana de pago 1-15 |
| 🟡 | Luz Ejemplo | 85,40 | 2026-12-20 | en 3 dia(s) ⚠️ vence el dia 20, fuera de tu ventana de pago 1-15 |
| 🟢 | Seguro Ejemplo | 1.050,00 | 2027-01-15 | en 29 dia(s) |

- **Total pendiente:** 1.292,59
- **Total vencido sin pagar:** 137,20 (1 boleta(s))
```

Código de salida: `1` si hay vencidas sin pagar (útil en scripts y cron),
`2` si el CSV tiene filas inválidas — se reportan con número de línea y
nunca se inventan ni se cuentan en los totales —, `0` si está todo en orden.

Tests: `python3 -m unittest discover -s tests -v`

---

# Scadenze — bill due dates without an account (EN)

One local CSV with your bills, nothing else: no account, no cloud, no keys.
Scadenze sorts by due date, flags overdue bills and those due within 3 days,
warns when a due date falls outside your payment window (e.g. you get paid
on the 10th and can only pay on days 1–15), and exports an `.ics` calendar
with a reminder 3 days before each due date. Python 3.9+, standard library
only, zero dependencies. Your data never leaves your machine.

```bash
pip install .
scadenze examples/boletas.csv --hoy 2026-12-17 --ventana 1-15
scadenze bills.csv --json
scadenze bills.csv --ics due-dates.ics
```

European amounts (`242,54`, `1.234,56`), `DD/MM/YYYY` or ISO dates, `;` or
`,` delimiter, optional `paid` column. Exit code `1` when unpaid bills are
overdue, `2` on invalid rows (reported by line number, never guessed).

---

# Scadenze — scadenze delle bollette senza account (IT)

Un CSV locale con le tue bollette e basta: niente account, niente cloud,
niente chiavi. Scadenze ordina per scadenza, segnala le bollette scadute e
quelle in scadenza entro 3 giorni, avvisa se una scadenza cade fuori dalla
tua finestra di pagamento (per esempio, se lo stipendio arriva il 10 e puoi
pagare solo dall'1 al 15) ed esporta un `.ics` con promemoria 3 giorni
prima. Python 3.9+, solo libreria standard, zero dipendenze. I tuoi dati
non lasciano mai il tuo computer.

```bash
pip install .
scadenze examples/boletas.csv --hoy 2026-12-17 --ventana 1-15
scadenze bollette.csv --json
scadenze bollette.csv --ics scadenze.ics
```

Importi europei (`242,54`, `1.234,56`), date `GG/MM/AAAA` o ISO, delimitatore
`;` o `,`, colonna `pagata` facoltativa. Codice di uscita `1` se ci sono
bollette scadute non pagate, `2` per righe non valide (segnalate con il
numero di riga, mai inventate).

Licencia / License / Licenza: MIT © 2026 Gaston
