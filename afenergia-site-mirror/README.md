# Mirror statico di www.afenergia.it

Ricostruito con `build_mirror.py` (cartella `E:\tmp\AF`) da
https://www.afenergia.it — WordPress + Flatsome, sitemap Yoast.

## Come usarlo offline
Doppio click su `index.html`, oppure dal terminale in questa cartella:

```powershell
python -m http.server 8080
```

e apri <http://localhost:8080/>.

## Struttura
- Le pagine sono salvate come `<percorso-url>/index.html` (es. `/servizi/bollette/`
  → `servizi/bollette/index.html`), così ogni URL del sito è raggiungibile.
- Gli asset di WordPress (`wp-content/`, font, immagini) sono in cartella
  dedicata con la stessa struttura del sito; i riferimenti HTML/CSS sono stati
  riscritti su percorsi relativi locali.

## Limiti noti (mirror statico)
1. **Moduli Contact Form 7 / admin-ajax.php**: il backend PHP non esiste offline,
   quindi i form non inviano. Lasciati come URL assoluti.
2. **Endpoint dinamici** (`/wp-json/`, `/download/<id>/` con Download Monitor,
   cart, feed): non scaricabili come statici; puntano al sito vivo.
3. **Area clienti** (`areaclienti.afenergia.it`, portale ASP.NET separato) e
   servizi esterni: restano link assoluti.
4. Script di terze parti (Google Analytics, Tag Manager, Complianz GDPR) sono
   presenti nel codice ma non eseguiti offline; il banner cookie resta visibile.
5. Video embed (YouTube) e mappe Google richiedono connessione.

## File di riferimento
- `build_mirror.py` — script completo (sitemap → pagine → asset BFS → rewrite → verifica).
- `_build.log` — log del processo di build.
