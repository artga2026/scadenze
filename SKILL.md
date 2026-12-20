# Scadenze — skill para agentes

Usá esta skill cuando el usuario quiera saber qué boletas vencen, cuáles
están atrasadas o cuánto debe en total, sin subir sus datos a ningún sitio.

## Cuándo
- El usuario tiene (o puede armar) un CSV de boletas con monto y vencimiento.
- Hay que avisar antes de la mora o revisar si los vencimientos caen dentro
  de su ventana de pago (por ejemplo, cobra el 10 y paga del 1 al 15).
- Quiere los vencimientos en su calendario (.ics).

## Cómo
1. Armá o pedí el CSV local: `nombre;monto;vencimiento;pagada`
   (montos europeos `242,54`, fechas `DD/MM/YYYY` o ISO, `pagada` opcional).
   Nunca inventes montos ni fechas: si falta un dato, pedilo.
2. Ejecutá: `PYTHONPATH=src python3 -m scadenze boletas.csv --ventana 1-15`
   (ajustá la ventana a la del usuario; `--hoy YYYY-MM-DD` solo para pruebas).
3. Reportá el semáforo tal cual: 🔴 vencida, 🟡 vence en ≤3 días, 🟢 ok,
   ✅ pagada, más total pendiente y total vencido. Código de salida 1 =
   hay vencidas sin pagar; 2 = filas inválidas (corregilas con el usuario,
   no las adivines).
4. Si pide calendario: `--ics vencimientos.ics` (un evento por boleta
   pendiente, alarma 3 días antes) y entregale el archivo.

Sin nube, sin claves, sin enviar datos fuera de la máquina.
