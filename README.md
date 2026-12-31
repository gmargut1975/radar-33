# Radar 33

Simulación de una cartera con **750 € ficticios**, del 26/12/2026 al 26/12/2027. Revisa 130 empresas y cuatro candidatas a «próxima Nextil», compra y vende sola según reglas fijas, y publica el resultado en una página web.

**No usa dinero real ni puede enviar órdenes a ningún bróker. No es asesoramiento financiero.**

## Cómo funciona
- `.github/workflows/radar.yml` ejecuta `gestor.py` y deja en cola la siguiente revisión para 30 minutos después, día y noche. La espera usa el temporizador del entorno `espera` (Settings → Environments): no lo borres.
- El horario programado de GitHub (minutos 11 y 41) queda como reserva, por si se corta la cadena.
- `cartera.json` guarda efectivo, posiciones y operaciones. Cada revisión queda en el historial de commits.
- `universo.txt` es la lista de empresas, con símbolos de Yahoo Finance.

Para revisar en el momento: **Actions → Radar 33 → Run workflow**.
Para pararlo: **Actions → Radar 33 → ··· → Disable workflow**.

## Ajustes, al principio de `gestor.py`
| Variable | Qué controla |
|---|---|
| `MIN_PRECIO`, `MAX_PRECIO` | Precio por acción admitido, en euros |
| `COMISION` | Comisión simulada por operación |
| `FALLOS_TECNICOS` | Señales técnicas que pueden fallar (0 = ninguna) |
| `MAX_DIAS` | Antigüedad máxima del precio para operar |

`CAPITAL` es la base para calcular la rentabilidad. No lo cambies con la simulación en marcha.

Precios de Yahoo Finance, con posible retraso y sin garantía. Sin impuestos ni dividendos. Si la fuente no da la deuda total, se estima como capital invertido menos patrimonio.

## Próximas Nextil
Empresas europeas en recuperación elegidas a mano (`semillero.json`), con normativa propia (`semillero.py`, lista `NORMAS`). El objetivo del grupo, entre el 10 % y el 40 %, está en `ajustes.json` y se cambia desde la pestaña **Porcentaje** de la web o en **Actions → Cambiar porcentaje → Run workflow**. Subirlo compra con el efectivo libre; bajarlo no vende nada. Si cambias una regla en el código, cambia también su texto en `NORMAS`.

## Tesis de inversión
Cada compra y cada venta genera una explicación didáctica en la pestaña **Tesis**: qué hace la empresa, por qué parecía barata, qué puede salir mal y cuándo se vendería. En las ventas añade el resultado y qué se aprende. Las escribe `tesis.py` con los datos usados por el bot; `empresas.txt` contiene la descripción de cada empresa.
