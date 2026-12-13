"""
i18n.py — textos de mcp-wikipedia en español, inglés, francés e italiano (contrato KASAII, «Idioma»).

Idioma:
  * al arrancar o instalar: KASAII_LANG; si no está, el del sistema (si es uno de los cuatro); si no, inglés;
  * en cada llamada MCP: cabeceras X-Kasaii-Lang o Accept-Language;
  * en la WebUI: ?lang= y postMessage({type: 'kasaii:lang'}).

Solo biblioteca estándar: lo usan el servidor y el instalador.
"""
from __future__ import annotations

import os
import subprocess
import sys

SUPPORTED = ("es", "en", "fr", "it")
_current = None


def norm(value) -> str | None:
    """'es-ES', 'fr_CH.UTF-8', 'IT' → 'es' / 'fr' / 'it'; None si no es uno de los cuatro."""
    v = str(value or "").strip().lower().replace("_", "-")
    v = v.split(":")[0].split(".")[0][:2]
    return v if v in SUPPORTED else None


def from_accept_language(header: str | None) -> str | None:
    if not header:
        return None
    items = []
    for i, part in enumerate(header.split(",")):
        bits = part.strip().split(";")
        q = 1.0
        for b in bits[1:]:
            if b.strip().startswith("q="):
                try:
                    q = float(b.strip()[2:])
                except ValueError:
                    q = 0
        items.append((-q, i, bits[0]))
    for _, _, code in sorted(items):
        n = norm(code)
        if n:
            return n
    return None


def system_lang() -> str | None:
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        v = os.environ.get(var)
        if v and v not in ("C", "POSIX", "C.UTF-8"):
            return norm(v)
    try:
        if os.name == "nt":
            import ctypes
            import locale
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return norm(locale.windows_locale.get(lcid, ""))
        if sys.platform == "darwin":
            out = subprocess.run(["defaults", "read", "-g", "AppleLocale"], capture_output=True,
                                 text=True, timeout=3).stdout
            return norm(out)
    except Exception:
        pass
    return None


def default_lang() -> str:
    return norm(os.environ.get("KASAII_LANG")) or system_lang() or "en"


def set_lang(lang) -> str:
    global _current
    _current = norm(lang) or default_lang()
    return _current


def current() -> str:
    return _current or set_lang(None)


def t(key: str, lang: str | None = None, /, **kw) -> str:
    """t(clave, idioma, **datos). El idioma va siempre en posición: así un dato llamado `lang`
    (p. ej. «Wikipedia en '{lang}'») no se confunde con el idioma del mensaje."""
    lang = norm(lang) or current()
    row = MESSAGES.get(key)
    if row is None:
        text = key
    else:
        text = row.get(lang) or row.get("en") or row.get("es") or key
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def table(key: str) -> dict:
    """{es: …, en: …, fr: …, it: …} para mcp.json (display_name, description)."""
    return dict(MESSAGES[key])


class LocalizedError(Exception):
    """Error con clave de texto: se traduce al idioma de quien lo va a leer."""

    def __init__(self, key: str, **params):
        self.key, self.params = key, params
        super().__init__(t(key, "en", **params))

    def render(self, lang: str | None = None) -> str:
        params = {k: (v.render(lang) if isinstance(v, LocalizedError) else v) for k, v in self.params.items()}
        return t(self.key, lang, **params)


def render(err, lang: str | None = None) -> str:
    return err.render(lang) if isinstance(err, LocalizedError) else str(err)


def _m(es, en, fr, it):
    return {"es": es, "en": en, "fr": fr, "it": it}


MESSAGES = {
    # ------------------------------------------------------------------ mcp.json
    "mcp_description": _m(
        "Wikipedia local (Kiwix): artículos en Markdown con su fuente, sin conexión a internet",
        "Local Wikipedia (Kiwix): articles in Markdown with their source, no internet needed",
        "Wikipédia locale (Kiwix) : articles en Markdown avec leur source, sans connexion internet",
        "Wikipedia locale (Kiwix): articoli in Markdown con la fonte, senza connessione a internet"),

    # ------------------------------------------------------------------ variantes de ZIM
    "flavour_mini": _m("solo la introducción de cada artículo (la más pequeña)",
                       "only the introduction of each article (the smallest)",
                       "seulement l'introduction de chaque article (la plus petite)",
                       "solo l'introduzione di ogni articolo (la più piccola)"),
    "flavour_nopic": _m("artículos completos, sin imágenes (recomendada)",
                        "full articles, without images (recommended)",
                        "articles complets, sans images (recommandée)",
                        "articoli completi, senza immagini (consigliata)"),
    "flavour_maxi": _m("artículos completos con imágenes (la más grande)",
                       "full articles with images (the largest)",
                       "articles complets avec images (la plus grande)",
                       "articoli completi con immagini (la più grande)"),

    # ------------------------------------------------------------------ descargas
    "dl_no_space": _m("Espacio insuficiente en {dir}: libre {free}, hace falta ~{need}",
                      "Not enough space in {dir}: {free} free, ~{need} needed",
                      "Espace insuffisant dans {dir} : {free} libres, ~{need} nécessaires",
                      "Spazio insufficiente in {dir}: liberi {free}, servono ~{need}"),
    "dl_incomplete": _m("Descarga incompleta ({done} de {total}); vuelve a intentarlo para reanudar",
                        "Incomplete download ({done} of {total}); try again to resume",
                        "Téléchargement incomplet ({done} sur {total}) ; réessayez pour reprendre",
                        "Download incompleto ({done} di {total}); riprova per riprendere"),
    "dl_cancelled": _m("Descarga cancelada", "Download cancelled", "Téléchargement annulé", "Download annullato"),
    "dl_running": _m("Ya hay una descarga en curso", "A download is already in progress",
                     "Un téléchargement est déjà en cours", "C'è già un download in corso"),

    # ------------------------------------------------------------------ kiwix y puertos (servidor)
    "kiwix_not_found": _m(
        "kiwix-serve no encontrado. Reinstala con el instalador, o pon su ruta en KIWIX_SERVE dentro de mcp-wikipedia.env.",
        "kiwix-serve not found. Reinstall with the installer, or set its path in KIWIX_SERVE in mcp-wikipedia.env.",
        "kiwix-serve introuvable. Réinstallez avec l'installateur, ou indiquez son chemin dans KIWIX_SERVE de mcp-wikipedia.env.",
        "kiwix-serve non trovato. Reinstalla con l'installer, oppure indica il percorso in KIWIX_SERVE di mcp-wikipedia.env."),
    "no_zim": _m("No hay ningún fichero .zim en {dir}. Descarga uno desde la pestaña Biblioteca.",
                 "There is no .zim file in {dir}. Download one from the Library tab.",
                 "Aucun fichier .zim dans {dir}. Téléchargez-en un depuis l'onglet Bibliothèque.",
                 "Nessun file .zim in {dir}. Scaricane uno dalla scheda Biblioteca."),
    "kiwix_failed": _m("kiwix-serve no arrancó: {err}", "kiwix-serve did not start: {err}",
                       "kiwix-serve n'a pas démarré : {err}", "kiwix-serve non si è avviato: {err}"),
    "kiwix_not_running": _m("kiwix-serve no está en marcha", "kiwix-serve is not running",
                            "kiwix-serve n'est pas lancé", "kiwix-serve non è in esecuzione"),
    "kiwix_exited": _m("kiwix-serve terminó al arrancar (código {code})", "kiwix-serve exited on start (code {code})",
                       "kiwix-serve s'est arrêté au démarrage (code {code})", "kiwix-serve si è chiuso all'avvio (codice {code})"),
    "kiwix_timeout": _m("kiwix-serve no respondió en {sec} s", "kiwix-serve did not answer within {sec} s",
                        "kiwix-serve n'a pas répondu en {sec} s", "kiwix-serve non ha risposto entro {sec} s"),
    "no_free_port": _m("No hay ningún puerto libre entre {lo} y {hi}", "No free port between {lo} and {hi}",
                       "Aucun port libre entre {lo} et {hi}", "Nessuna porta libera tra {lo} e {hi}"),
    "pinned_port_busy": _m("El puerto fijado {port} está ocupado", "The pinned port {port} is in use",
                           "Le port fixé {port} est occupé", "La porta fissata {port} è occupata"),
    "kx_unreachable": _m("Kiwix no responde en {url}: {err}", "Kiwix is not answering at {url}: {err}",
                         "Kiwix ne répond pas sur {url} : {err}", "Kiwix non risponde su {url}: {err}"),
    "kx_search_failed": _m("La búsqueda en Kiwix falló: {err}", "The Kiwix search failed: {err}",
                           "La recherche Kiwix a échoué : {err}", "La ricerca in Kiwix non è riuscita: {err}"),
    "kx_bad_path": _m("Ruta no válida: {path}", "Invalid path: {path}", "Chemin non valide : {path}",
                      "Percorso non valido: {path}"),
    "kx_http": _m("Kiwix devolvió {code} para {path}", "Kiwix returned {code} for {path}",
                  "Kiwix a renvoyé {code} pour {path}", "Kiwix ha restituito {code} per {path}"),

    # ------------------------------------------------------------------ registro del servidor
    "log_zim_missing": _m("⚠️  WIKI_ZIM={zim} no existe; se elige otro.", "⚠️  WIKI_ZIM={zim} does not exist; choosing another.",
                          "⚠️  WIKI_ZIM={zim} n'existe pas ; un autre est choisi.", "⚠️  WIKI_ZIM={zim} non esiste; se ne sceglie un altro."),
    "log_zim_other_lang": _m("⚠️  No hay ZIM en '{lang}'; se usa {file}.", "⚠️  No ZIM in '{lang}'; using {file}.",
                             "⚠️  Aucun ZIM en « {lang} » ; utilisation de {file}.", "⚠️  Nessun ZIM in '{lang}'; si usa {file}."),
    "log_kiwix_path_missing": _m("⚠️  KIWIX_SERVE={path} no existe; se busca en otros sitios.",
                                 "⚠️  KIWIX_SERVE={path} does not exist; looking elsewhere.",
                                 "⚠️  KIWIX_SERVE={path} n'existe pas ; recherche ailleurs.",
                                 "⚠️  KIWIX_SERVE={path} non esiste; si cerca altrove."),
    "log_stale_kiwix": _m("🧹 Terminando kiwix-serve de un arranque anterior (PID {pid})",
                          "🧹 Stopping kiwix-serve left from a previous start (PID {pid})",
                          "🧹 Arrêt d'un kiwix-serve resté d'un démarrage précédent (PID {pid})",
                          "🧹 Chiusura di un kiwix-serve rimasto da un avvio precedente (PID {pid})"),
    "log_missing_dep": _m("❌ Falta una dependencia ({err}). Reinstala con el instalador.",
                          "❌ A dependency is missing ({err}). Reinstall with the installer.",
                          "❌ Une dépendance manque ({err}). Réinstallez avec l'installateur.",
                          "❌ Manca una dipendenza ({err}). Reinstalla con l'installer."),
    "log_kiwix_ready": _m("✅ Kiwix en {url}  ({file})", "✅ Kiwix at {url}  ({file})",
                          "✅ Kiwix sur {url}  ({file})", "✅ Kiwix su {url}  ({file})"),
    "log_kiwix_port_failed": _m("⚠️  kiwix-serve en :{port}: {err}", "⚠️  kiwix-serve on :{port}: {err}",
                                "⚠️  kiwix-serve sur :{port} : {err}", "⚠️  kiwix-serve su :{port}: {err}"),
    "log_downloaded": _m("✅ Descargado {file}", "✅ Downloaded {file}", "✅ {file} téléchargé", "✅ Scaricato {file}"),
    "log_download_failed": _m("❌ Descarga de {file}: {err}", "❌ Download of {file}: {err}",
                              "❌ Téléchargement de {file} : {err}", "❌ Download di {file}: {err}"),
    "log_already_running": _m("❌ mcp-wikipedia ya está en marcha ({url}). No se arranca una segunda instancia.",
                              "❌ mcp-wikipedia is already running ({url}). A second instance is not started.",
                              "❌ mcp-wikipedia est déjà lancé ({url}). Une deuxième instance n'est pas démarrée.",
                              "❌ mcp-wikipedia è già in esecuzione ({url}). Non si avvia una seconda istanza."),
    "log_old_service": _m("❌ Ya responde un mcp-wikipedia en el puerto {port} (¿un servicio antiguo?). Desactívalo con el instalador, o en Linux: systemctl --user disable --now wikipedia-mcp.service kiwix-wiki.service",
                          "❌ An mcp-wikipedia is already answering on port {port} (an old service?). Disable it with the installer, or on Linux: systemctl --user disable --now wikipedia-mcp.service kiwix-wiki.service",
                          "❌ Un mcp-wikipedia répond déjà sur le port {port} (un ancien service ?). Désactivez-le avec l'installateur, ou sous Linux : systemctl --user disable --now wikipedia-mcp.service kiwix-wiki.service",
                          "❌ Un mcp-wikipedia risponde già sulla porta {port} (un vecchio servizio?). Disattivalo con l'installer, o su Linux: systemctl --user disable --now wikipedia-mcp.service kiwix-wiki.service"),
    "log_mcp_ready": _m("✅ MCP Wikipedia en {url}", "✅ MCP Wikipedia at {url}", "✅ MCP Wikipedia sur {url}",
                        "✅ MCP Wikipedia su {url}"),
    "log_webui": _m("🌐 WebUI en {url}", "🌐 WebUI at {url}", "🌐 Interface web sur {url}", "🌐 Interfaccia web su {url}"),
    "log_limited": _m("   (funciona en modo limitado hasta que haya kiwix-serve y un ZIM)",
                      "   (running in limited mode until there is kiwix-serve and a ZIM)",
                      "   (fonctionne en mode limité tant qu'il n'y a pas kiwix-serve et un ZIM)",
                      "   (funziona in modalità limitata finché non ci sono kiwix-serve e uno ZIM)"),
    "log_stopping": _m("⏹  Parando mcp-wikipedia…", "⏹  Stopping mcp-wikipedia…", "⏹  Arrêt de mcp-wikipedia…",
                       "⏹  Arresto di mcp-wikipedia…"),

    # ------------------------------------------------------------------ herramientas (textos para el usuario)
    "tool_query_required": _m("Falta el argumento 'query' (texto), por ejemplo {{\"query\": \"{example}\"}}.",
                              "Argument 'query' (text) is required, e.g. {{\"query\": \"{example}\"}}.",
                              "L'argument 'query' (texte) est obligatoire, par exemple {{\"query\": \"{example}\"}}.",
                              "Manca l'argomento 'query' (testo), per esempio {{\"query\": \"{example}\"}}."),
    "tool_no_article": _m("No se ha encontrado ningún artículo para «{q}». Prueba list_articles con otras palabras, o un título más general.",
                          "No article found for “{q}”. Try list_articles with other words, or a more general title.",
                          "Aucun article trouvé pour « {q} ». Essayez list_articles avec d'autres mots, ou un titre plus général.",
                          "Nessun articolo trovato per «{q}». Prova list_articles con altre parole, o un titolo più generale."),
    "tool_no_matches": _m("Ningún artículo coincide con «{q}». Prueba con otras palabras o con menos.",
                          "No articles match “{q}”. Try other or fewer words.",
                          "Aucun article ne correspond à « {q} ». Essayez d'autres mots, ou moins de mots.",
                          "Nessun articolo corrisponde a «{q}». Prova con altre parole o con meno parole."),
    "tool_no_path": _m("No hay ningún artículo en {path}. Usa la ruta tal como la muestra list_articles, o llama a get_article solo con la consulta.",
                       "There is no article at {path}. Use the path exactly as list_articles shows it, or call get_article with just the query.",
                       "Il n'y a pas d'article à {path}. Utilisez le chemin exactement comme list_articles l'affiche, ou appelez get_article avec la seule requête.",
                       "Non c'è nessun articolo in {path}. Usa il percorso esattamente come lo mostra list_articles, oppure chiama get_article solo con la query."),
    "tool_unavailable": _m("La Wikipedia local no está disponible: {err}", "The local Wikipedia is not available: {err}",
                           "La Wikipédia locale n'est pas disponible : {err}", "La Wikipedia locale non è disponibile: {err}"),
    "tool_error": _m("Error: {err}", "Error: {err}", "Erreur : {err}", "Errore: {err}"),
    "tool_unknown": _m("Herramienta desconocida: {name}", "Unknown tool: {name}", "Outil inconnu : {name}",
                       "Strumento sconosciuto: {name}"),
    "tool_source": _m("Fuente: Wikipedia (copia local {book}), artículo «{title}».",
                      "Source: Wikipedia (local copy {book}), article “{title}”.",
                      "Source : Wikipédia (copie locale {book}), article « {title} ».",
                      "Fonte: Wikipedia (copia locale {book}), articolo «{title}»."),

    # ------------------------------------------------------------------ API de la WebUI
    "api_host": _m("Host no permitido", "Host not allowed", "Hôte non autorisé", "Host non consentito"),
    "api_origin": _m("Origen no permitido", "Origin not allowed", "Origine non autorisée", "Origine non consentita"),
    "api_header": _m("Falta la cabecera X-Wiki-UI", "Missing X-Wiki-UI header", "En-tête X-Wiki-UI manquant",
                     "Manca l'intestazione X-Wiki-UI"),
    "api_listing": _m("No se pudo leer el listado de {url}: {err}", "Could not read the listing at {url}: {err}",
                      "Impossible de lire la liste de {url} : {err}", "Impossibile leggere l'elenco di {url}: {err}"),
    "api_bad_zim": _m("Nombre de ZIM no válido", "Invalid ZIM name", "Nom de ZIM non valide", "Nome di ZIM non valido"),
    "api_not_in_folder": _m("Ese ZIM no está en la carpeta", "That ZIM is not in the folder",
                            "Ce ZIM n'est pas dans le dossier", "Quello ZIM non è nella cartella"),
    "api_bad_name": _m("Nombre no válido", "Invalid name", "Nom non valide", "Nome non valido"),
    "api_in_use": _m("Es el ZIM en uso: elige otro antes de borrarlo", "It is the ZIM in use: choose another before deleting it",
                     "C'est le ZIM utilisé : choisissez-en un autre avant de le supprimer",
                     "È lo ZIM in uso: scegline un altro prima di eliminarlo"),
    "api_downloading": _m("Se está descargando", "It is being downloaded", "Il est en cours de téléchargement",
                          "È in fase di download"),
    "api_not_found": _m("No existe", "It does not exist", "Il n'existe pas", "Non esiste"),
    "api_bad_lang": _m("Idioma no válido", "Invalid language", "Langue non valide", "Lingua non valida"),
    "api_not_number": _m("{key} debe ser un número", "{key} must be a number", "{key} doit être un nombre",
                         "{key} deve essere un numero"),
    "api_out_of_range": _m("{key} fuera de rango (50–100000)", "{key} out of range (50–100000)",
                           "{key} hors limites (50–100000)", "{key} fuori intervallo (50–100000)"),

    # ------------------------------------------------------------------ zim_download.py / wiki.py (línea de órdenes)
    "cli_looking": _m("==> Buscando ZIM de Wikipedia ({lang}) en {url}", "==> Looking for Wikipedia ZIMs ({lang}) at {url}",
                      "==> Recherche des ZIM de Wikipédia ({lang}) sur {url}", "==> Ricerca degli ZIM di Wikipedia ({lang}) su {url}"),
    "cli_listing_failed": _m("❌ No se pudo leer el listado: {err}", "❌ Could not read the listing: {err}",
                             "❌ Impossible de lire la liste : {err}", "❌ Impossibile leggere l'elenco: {err}"),
    "cli_no_zim": _m("❌ No hay ZIM de Wikipedia para '{lang}'", "❌ There is no Wikipedia ZIM for '{lang}'",
                     "❌ Il n'y a pas de ZIM de Wikipédia pour « {lang} »", "❌ Non c'è nessuno ZIM di Wikipedia per '{lang}'"),
    "cli_choose": _m("Elige número o nombre (mini/nopic/maxi): ", "Choose number or name (mini/nopic/maxi): ",
                     "Choisissez un numéro ou un nom (mini/nopic/maxi) : ", "Scegli numero o nome (mini/nopic/maxi): "),
    "cli_variant_missing": _m("❌ La variante '{v}' no está disponible", "❌ The '{v}' edition is not available",
                              "❌ La variante « {v} » n'est pas disponible", "❌ La variante '{v}' non è disponibile"),
    "cli_exists": _m("✅ Ya existe: {path}", "✅ Already there: {path}", "✅ Existe déjà : {path}", "✅ Esiste già: {path}"),
    "cli_downloading": _m("==> Descargando {file} (se puede interrumpir y reanudar)",
                          "==> Downloading {file} (can be interrupted and resumed)",
                          "==> Téléchargement de {file} (peut être interrompu et repris)",
                          "==> Download di {file} (si può interrompere e riprendere)"),
    "cli_interrupted": _m("⏸  Interrumpido. Vuelve a ejecutarlo para reanudar.", "⏸  Interrupted. Run it again to resume.",
                          "⏸  Interrompu. Relancez-le pour reprendre.", "⏸  Interrotto. Eseguilo di nuovo per riprendere."),
    "cli_saved": _m("🎉 Guardado en {path}", "🎉 Saved to {path}", "🎉 Enregistré dans {path}", "🎉 Salvato in {path}"),
    "cli_not_running": _m("(¿está en marcha el servidor? Arráncalo desde KASAII)",
                          "(is the server running? Start it from KASAII)",
                          "(le serveur est-il lancé ? Démarrez-le depuis KASAII)",
                          "(il server è in esecuzione? Avvialo da KASAII)"),
    "cli_no_results": _m("⚠️ Sin resultados para: {q}", "⚠️ No results for: {q}", "⚠️ Aucun résultat pour : {q}",
                         "⚠️ Nessun risultato per: {q}"),

    # ------------------------------------------------------------------ instalador
    "py_too_old": _m("❌ Hace falta Python 3.9 o posterior.", "❌ Python 3.9 or later is required.",
                     "❌ Python 3.9 ou ultérieur est nécessaire.", "❌ Serve Python 3.9 o successivo."),
    "step_services": _m("Servicios de versiones anteriores", "Services from previous versions",
                        "Services des versions précédentes", "Servizi delle versioni precedenti"),
    "step_copy": _m("Copiar ficheros", "Copy files", "Copie des fichiers", "Copia dei file"),
    "step_config": _m("Configuración (mcp-wikipedia.env)", "Configuration (mcp-wikipedia.env)",
                      "Configuration (mcp-wikipedia.env)", "Configurazione (mcp-wikipedia.env)"),
    "step_venv": _m("Entorno de Python (.venv)", "Python environment (.venv)", "Environnement Python (.venv)",
                    "Ambiente Python (.venv)"),
    "step_kiwix": _m("kiwix-serve", "kiwix-serve", "kiwix-serve", "kiwix-serve"),
    "step_zim": _m("Wikipedia (ZIM)", "Wikipedia (ZIM)", "Wikipédia (ZIM)", "Wikipedia (ZIM)"),
    "step_service": _m("Servicio (--service)", "Service (--service)", "Service (--service)", "Servizio (--service)"),
    "dry_write": _m("   (dry-run) escribiría {path}", "   (dry-run) would write {path}",
                    "   (dry-run) écrirait {path}", "   (dry-run) scriverebbe {path}"),
    "dry_remove": _m("   (dry-run) borraría {path}", "   (dry-run) would delete {path}",
                     "   (dry-run) supprimerait {path}", "   (dry-run) eliminerebbe {path}"),
    "dry_copy": _m("   (dry-run) copiaría {item}", "   (dry-run) would copy {item}", "   (dry-run) copierait {item}",
                   "   (dry-run) copierebbe {item}"),
    "dry_venv": _m("   (dry-run) crearía .venv e instalaría requirements.txt",
                   "   (dry-run) would create .venv and install requirements.txt",
                   "   (dry-run) créerait .venv et installerait requirements.txt",
                   "   (dry-run) creerebbe .venv e installerebbe requirements.txt"),
    "dry_download": _m("   (dry-run) descargaría {file}", "   (dry-run) would download {file}",
                       "   (dry-run) téléchargerait {file}", "   (dry-run) scaricherebbe {file}"),
    "not_found": _m("no encontrado", "not found", "introuvable", "non trovato"),
    "remove_failed": _m("No se pudo borrar {path}: {err}", "Could not delete {path}: {err}",
                        "Impossible de supprimer {path} : {err}", "Impossibile eliminare {path}: {err}"),
    "svc_disable": _m("Desactivando el servicio antiguo {unit}", "Disabling the old service {unit}",
                      "Désactivation de l'ancien service {unit}", "Disattivazione del vecchio servizio {unit}"),
    "svc_system_unit": _m("Hay una unidad de sistema antigua: {path}. Quítala con:",
                          "There is an old system unit: {path}. Remove it with:",
                          "Il reste une ancienne unité système : {path}. Supprimez-la avec :",
                          "C'è una vecchia unità di sistema: {path}. Rimuovila con:"),
    "svc_launchagent": _m("Quitando el LaunchAgent {label}", "Removing the LaunchAgent {label}",
                          "Suppression du LaunchAgent {label}", "Rimozione del LaunchAgent {label}"),
    "svc_task": _m("Quitando la tarea programada «{task}»", "Removing the scheduled task “{task}”",
                   "Suppression de la tâche planifiée « {task} »", "Rimozione dell'attività pianificata «{task}»"),
    "svc_startup": _m("Quitando {name} de la carpeta Inicio", "Removing {name} from the Startup folder",
                      "Suppression de {name} du dossier Démarrage", "Rimozione di {name} dalla cartella Esecuzione automatica"),
    "svc_created": _m("   ✅ Servicio {name}", "   ✅ Service {name}", "   ✅ Service {name}", "   ✅ Servizio {name}"),
    "svc_task_created": _m("   ✅ Tarea «{task}» (al iniciar sesión; registro en {log})",
                           "   ✅ Task “{task}” (at sign-in; log in {log})",
                           "   ✅ Tâche « {task} » (à l'ouverture de session ; journal dans {log})",
                           "   ✅ Attività «{task}» (all'accesso; registro in {log})"),
    "svc_task_listed": _m("Tarea programada «{task}»", "Scheduled task “{task}”", "Tâche planifiée « {task} »",
                          "Attività pianificata «{task}»"),
    "kiwix_no_binaries": _m("No hay binarios de kiwix-tools para {system}.", "There are no kiwix-tools binaries for {system}.",
                            "Il n'existe pas de binaires kiwix-tools pour {system}.", "Non esistono binari di kiwix-tools per {system}."),
    "read_failed": _m("No se pudo leer {url}: {err}", "Could not read {url}: {err}", "Impossible de lire {url} : {err}",
                      "Impossibile leggere {url}: {err}"),
    "kiwix_no_package": _m("No se encontró un paquete de kiwix-tools para este sistema en el listado.",
                           "No kiwix-tools package for this system was found in the listing.",
                           "Aucun paquet kiwix-tools pour ce système n'a été trouvé dans la liste.",
                           "Nell'elenco non c'è un pacchetto kiwix-tools per questo sistema."),
    "kiwix_downloading": _m("Descargando kiwix-tools: {name}", "Downloading kiwix-tools: {name}",
                            "Téléchargement de kiwix-tools : {name}", "Download di kiwix-tools: {name}"),
    "progress_kiwix": _m("Descargando kiwix-serve", "Downloading kiwix-serve", "Téléchargement de kiwix-serve",
                         "Download di kiwix-serve"),
    "download_failed": _m("Descarga fallida: {err}", "Download failed: {err}", "Échec du téléchargement : {err}",
                          "Download non riuscito: {err}"),
    "sha_mismatch": _m("La suma SHA-256 de kiwix-tools no coincide; no se instala.",
                       "The kiwix-tools SHA-256 checksum does not match; it is not installed.",
                       "La somme SHA-256 de kiwix-tools ne correspond pas ; il n'est pas installé.",
                       "Il checksum SHA-256 di kiwix-tools non corrisponde; non viene installato."),
    "sha_missing": _m("No se pudo leer la suma SHA-256 ({url}); por seguridad no se instala kiwix-tools.",
                      "Could not read the SHA-256 checksum ({url}); for safety kiwix-tools is not installed.",
                      "Impossible de lire la somme SHA-256 ({url}) ; par sécurité, kiwix-tools n'est pas installé.",
                      "Impossibile leggere il checksum SHA-256 ({url}); per sicurezza kiwix-tools non viene installato."),
    "api_kiwix_busy": _m("Ya se está descargando kiwix-serve", "kiwix-serve is already being downloaded",
                         "kiwix-serve est déjà en cours de téléchargement", "kiwix-serve è già in download"),
    "log_kiwix_installed": _m("✅ kiwix-serve instalado en {path}", "✅ kiwix-serve installed in {path}",
                              "✅ kiwix-serve installé dans {path}", "✅ kiwix-serve installato in {path}"),
    "sha_ok": _m("   suma SHA-256 correcta", "   SHA-256 checksum OK", "   somme SHA-256 correcte", "   checksum SHA-256 corretto"),
    "kiwix_no_exe": _m("El paquete no contiene kiwix-serve.", "The package does not contain kiwix-serve.",
                       "Le paquet ne contient pas kiwix-serve.", "Il pacchetto non contiene kiwix-serve."),
    "kiwix_missing": _m("No hay kiwix-serve. El servidor arrancará en modo limitado hasta que lo instales:",
                        "There is no kiwix-serve. The server will start in limited mode until you install it:",
                        "Il n'y a pas de kiwix-serve. Le serveur démarrera en mode limité jusqu'à son installation :",
                        "kiwix-serve non c'è. Il server partirà in modalità limitata finché non lo installi:"),
    "kiwix_hint_apt": _m("     sudo apt install kiwix-tools    (o el paquete de tu distribución)",
                         "     sudo apt install kiwix-tools    (or your distribution's package)",
                         "     sudo apt install kiwix-tools    (ou le paquet de votre distribution)",
                         "     sudo apt install kiwix-tools    (o il pacchetto della tua distribuzione)"),
    "kiwix_hint_manual": _m("     o descarga kiwix-tools de {url} y copia kiwix-serve en {dir}",
                            "     or download kiwix-tools from {url} and copy kiwix-serve to {dir}",
                            "     ou téléchargez kiwix-tools depuis {url} et copiez kiwix-serve dans {dir}",
                            "     oppure scarica kiwix-tools da {url} e copia kiwix-serve in {dir}"),
    "kiwix_hint_env": _m("     o pon su ruta en KIWIX_SERVE dentro de {file}", "     or set its path in KIWIX_SERVE in {file}",
                         "     ou indiquez son chemin dans KIWIX_SERVE de {file}", "     oppure indica il percorso in KIWIX_SERVE di {file}"),
    "old_venv": _m("   Borrando el entorno antiguo venv/ (ahora es .venv/)", "   Deleting the old venv/ environment (now .venv/)",
                   "   Suppression de l'ancien environnement venv/ (désormais .venv/)",
                   "   Eliminazione del vecchio ambiente venv/ (ora è .venv/)"),
    "venv_failed": _m("No se pudo crear el entorno virtual{hint}:\n{err}", "Could not create the virtual environment{hint}:\n{err}",
                      "Impossible de créer l'environnement virtuel{hint} :\n{err}", "Impossibile creare l'ambiente virtuale{hint}:\n{err}"),
    "busy_pip": _m("Instalando dependencias de Python", "Installing Python dependencies",
                   "Installation des dépendances Python", "Installazione delle dipendenze Python"),
    "pip_failed": _m("pip no pudo instalar las dependencias (mira el registro).",
                     "pip could not install the dependencies (see the log).",
                     "pip n'a pas pu installer les dépendances (voir le journal).",
                     "pip non è riuscito a installare le dipendenze (vedi il registro)."),
    "venv_ok": _m("   ✅ .venv listo", "   ✅ .venv ready", "   ✅ .venv prêt", "   ✅ .venv pronto"),
    "ask_wiki_lang": _m("Idioma de la Wikipedia", "Wikipedia language", "Langue de la Wikipédia", "Lingua della Wikipedia"),
    "ask_wiki_lang_text": _m("Código de idioma del ZIM.", "Language code of the ZIM.", "Code de langue du ZIM.",
                             "Codice di lingua dello ZIM."),
    "invalid_lang": _m("Idioma no válido: {lang}", "Invalid language: {lang}", "Langue non valide : {lang}",
                       "Lingua non valida: {lang}"),
    "zim_have": _m("   Ya hay Wikipedia en '{lang}': {file}", "   There is already a Wikipedia in '{lang}': {file}",
                   "   Il y a déjà une Wikipédia en « {lang} » : {file}", "   C'è già una Wikipedia in '{lang}': {file}"),
    "busy_listing": _m("Consultando las versiones de Wikipedia en '{lang}'", "Checking the Wikipedia editions in '{lang}'",
                       "Consultation des versions de Wikipédia en « {lang} »", "Ricerca delle versioni di Wikipedia in '{lang}'"),
    "zim_listing_failed": _m("No se pudo leer el listado de {url} ({err}). Descárgala luego desde la WebUI.",
                             "Could not read the listing at {url} ({err}). Download it later from the WebUI.",
                             "Impossible de lire la liste de {url} ({err}). Téléchargez-la plus tard depuis l'interface web.",
                             "Impossibile leggere l'elenco di {url} ({err}). Scaricala più tardi dall'interfaccia web."),
    "zim_none_lang": _m("No hay Wikipedia en '{lang}'.", "There is no Wikipedia in '{lang}'.",
                        "Il n'y a pas de Wikipédia en « {lang} ».", "Non c'è una Wikipedia in '{lang}'."),
    "ask_other_lang": _m("No hay Wikipedia en «{lang}»", "There is no Wikipedia in “{lang}”",
                         "Il n'y a pas de Wikipédia en « {lang} »", "Non c'è una Wikipedia in «{lang}»"),
    "ask_other_lang_text": _m("Escribe otro código de idioma, o déjalo vacío para no descargar ninguna ahora.",
                              "Type another language code, or leave it empty to download none now.",
                              "Saisissez un autre code de langue, ou laissez vide pour ne rien télécharger maintenant.",
                              "Scrivi un altro codice di lingua, o lascialo vuoto per non scaricarne nessuna ora."),
    "opt_none": _m("Ninguna por ahora", "None for now", "Aucune pour l'instant", "Nessuna per ora"),
    "opt_none_desc": _m("se puede descargar luego desde la WebUI (pestaña Biblioteca)",
                        "it can be downloaded later from the WebUI (Library tab)",
                        "elle peut être téléchargée plus tard depuis l'interface web (onglet Bibliothèque)",
                        "si può scaricare più tardi dall'interfaccia web (scheda Biblioteca)"),
    "ask_zim": _m("¿Qué versión de Wikipedia quieres descargar?", "Which Wikipedia edition do you want to download?",
                  "Quelle version de Wikipédia voulez-vous télécharger ?", "Quale versione di Wikipedia vuoi scaricare?"),
    "ask_zim_text": _m("Idioma: {lang}. Se descarga al final; se puede parar y reanudar.",
                       "Language: {lang}. It is downloaded at the end; it can be stopped and resumed.",
                       "Langue : {lang}. Le téléchargement se fait à la fin ; il peut être arrêté et repris.",
                       "Lingua: {lang}. Si scarica alla fine; si può fermare e riprendere."),
    "zim_no_variant": _m("La variante '{v}' no existe para '{lang}'.", "The '{v}' edition does not exist for '{lang}'.",
                         "La variante « {v} » n'existe pas pour « {lang} ».", "La variante '{v}' non esiste per '{lang}'."),
    "zim_ok": _m("   ✅ ZIM: {file}", "   ✅ ZIM: {file}", "   ✅ ZIM : {file}", "   ✅ ZIM: {file}"),
    "zim_missing": _m("No hay ZIM en '{lang}'. Descárgalo luego desde la WebUI (pestaña Biblioteca).",
                      "No ZIM in '{lang}'. Download it later from the WebUI (Library tab).",
                      "Aucun ZIM en « {lang} ». Téléchargez-le plus tard depuis l'interface web (onglet Bibliothèque).",
                      "Nessuno ZIM in '{lang}'. Scaricalo più tardi dall'interfaccia web (scheda Biblioteca)."),
    "zim_downloading": _m("   Descargando {file} (Ctrl+C o «Parar descarga» para parar; se reanuda al repetir)",
                          "   Downloading {file} (Ctrl+C or “Stop download” to stop; it resumes when run again)",
                          "   Téléchargement de {file} (Ctrl+C ou « Arrêter » pour arrêter ; il reprend en relançant)",
                          "   Download di {file} (Ctrl+C o «Ferma download» per fermare; riprende rilanciandolo)"),
    "progress_file": _m("Descargando {file}", "Downloading {file}", "Téléchargement de {file}", "Download di {file}"),
    "zim_stopped": _m("Descarga parada. Repite el instalador o reanúdala desde la WebUI (pestaña Biblioteca).",
                      "Download stopped. Run the installer again or resume it from the WebUI (Library tab).",
                      "Téléchargement arrêté. Relancez l'installateur ou reprenez-le depuis l'interface web (onglet Bibliothèque).",
                      "Download fermato. Rilancia l'installer o riprendilo dall'interfaccia web (scheda Biblioteca)."),
    "zim_failed": _m("Descarga fallida: {err}. Puedes reanudarla desde la WebUI.",
                     "Download failed: {err}. You can resume it from the WebUI.",
                     "Échec du téléchargement : {err}. Vous pouvez le reprendre depuis l'interface web.",
                     "Download non riuscito: {err}. Puoi riprenderlo dall'interfaccia web."),
    "st_folder": _m("Carpeta", "Folder", "Dossier", "Cartella"),
    "st_exists": _m("(existe)", "(exists)", "(existe)", "(esiste)"),
    "st_not_installed": _m("(no instalado)", "(not installed)", "(non installé)", "(non installato)"),
    "st_launcher": _m("Lanzador", "Launcher", "Lanceur", "Avvio"),
    "yes": _m("sí", "yes", "oui", "sì"),
    "no": _m("no", "no", "non", "no"),
    "none": _m("ninguno", "none", "aucun", "nessuno"),
    "st_mcp_pending": _m("(aún no; lo escribe el servidor al arrancar)", "(not yet; the server writes it on start)",
                         "(pas encore ; le serveur l'écrit au démarrage)", "(non ancora; lo scrive il server all'avvio)"),
    "st_services": _m("Servicios", "Services", "Services", "Servizi"),
    "un_will_delete": _m("Se borrará {target}{extra} y los servicios de mcp-wikipedia.",
                         "{target}{extra} and the mcp-wikipedia services will be deleted.",
                         "{target}{extra} et les services de mcp-wikipedia seront supprimés.",
                         "Verranno eliminati {target}{extra} e i servizi di mcp-wikipedia."),
    "un_keep_zim": _m(" (salvo zim/)", " (except zim/)", " (sauf zim/)", " (tranne zim/)"),
    "un_with_zim": _m(" (incluidos los ZIM)", " (including the ZIMs)", " (y compris les ZIM)", " (inclusi gli ZIM)"),
    "ask_continue": _m("¿Continuar?", "Continue?", "Continuer ?", "Continuare?"),
    "uninstalled": _m("✅ Desinstalado.", "✅ Uninstalled.", "✅ Désinstallé.", "✅ Disinstallato."),
    "not_root": _m("No ejecutes el instalador como root.", "Do not run the installer as root.",
                   "N'exécutez pas l'installateur en tant que root.", "Non eseguire l'installer come root."),
    "h_title": _m(" mcp-wikipedia para KASAII · {system}", " mcp-wikipedia for KASAII · {system}",
                  " mcp-wikipedia pour KASAII · {system}", " mcp-wikipedia per KASAII · {system}"),
    "h_target": _m("Destino", "Target", "Destination", "Destinazione"),
    "h_service": _m("Servicio", "Service", "Service", "Servizio"),
    "h_service_yes": _m("sí (--service)", "yes (--service)", "oui (--service)", "sì (--service)"),
    "h_service_no": _m("no (lo arranca KASAII)", "no (KASAII starts it)", "non (KASAII le démarre)", "no (lo avvia KASAII)"),
    "run_from_download": _m("Ejecuta el instalador desde la carpeta descargada, no desde la de destino.",
                            "Run the installer from the downloaded folder, not from the target folder.",
                            "Lancez l'installateur depuis le dossier téléchargé, pas depuis le dossier de destination.",
                            "Esegui l'installer dalla cartella scaricata, non da quella di destinazione."),
    "ask_install": _m("¿Instalar mcp-wikipedia?", "Install mcp-wikipedia?", "Installer mcp-wikipedia ?", "Installare mcp-wikipedia?"),
    "ask_install_text": _m("Se instalará en {target}. No se crea ningún servicio: lo arranca KASAII.",
                           "It will be installed in {target}. No service is created: KASAII starts it.",
                           "Il sera installé dans {target}. Aucun service n'est créé : KASAII le démarre.",
                           "Verrà installato in {target}. Non si crea nessun servizio: lo avvia KASAII."),
    "install_cancelled": _m("Instalación cancelada.", "Installation cancelled.", "Installation annulée.", "Installazione annullata."),
    "sum_installed": _m("Instalado en {target}", "Installed in {target}", "Installé dans {target}", "Installato in {target}"),
    "sum_service": _m("Arranque: lo hace el servicio creado con --service", "Start-up: done by the service created with --service",
                      "Démarrage : assuré par le service créé avec --service", "Avvio: lo fa il servizio creato con --service"),
    "sum_open": _m("Abre KASAII o pulsa ▶ en 🧠 → Servidores MCP", "Open KASAII or press ▶ in 🧠 → MCP servers",
                   "Ouvrez KASAII ou appuyez sur ▶ dans 🧠 → Serveurs MCP", "Apri KASAII o premi ▶ in 🧠 → Server MCP"),
    "sum_webui": _m("La WebUI de Wikipedia aparece en el panel 📚 de KASAII (mcp.json → web_url)",
                    "The Wikipedia WebUI shows up in the KASAII 📚 panel (mcp.json → web_url)",
                    "L'interface web de Wikipédia apparaît dans le panneau 📚 de KASAII (mcp.json → web_url)",
                    "L'interfaccia web di Wikipedia compare nel pannello 📚 di KASAII (mcp.json → web_url)"),
    "sum_manual": _m("Prueba manual: {launcher}", "Manual test: {launcher}", "Test manuel : {launcher}", "Prova manuale: {launcher}"),
    "cancelled": _m("Cancelado.", "Cancelled.", "Annulé.", "Annullato."),
    "cancelled_ctrlc": _m("Cancelado desde la terminal (Ctrl+C).", "Cancelled from the terminal (Ctrl+C).",
                          "Annulé depuis le terminal (Ctrl+C).", "Annullato dal terminale (Ctrl+C)."),
    "arg_description": _m("Instalador de mcp-wikipedia para KASAII", "mcp-wikipedia installer for KASAII",
                          "Installateur de mcp-wikipedia pour KASAII", "Installer di mcp-wikipedia per KASAII"),
    "arg_lang": _m("idioma de la Wikipedia (en, es, ca…)", "Wikipedia language (en, es, ca…)",
                   "langue de la Wikipédia (en, es, ca…)", "lingua della Wikipedia (en, es, ca…)"),
    "arg_zim": _m("variante a descargar", "edition to download", "variante à télécharger", "variante da scaricare"),
    "arg_no_download": _m("no descarga ningún ZIM", "do not download any ZIM", "ne télécharge aucun ZIM", "non scarica nessuno ZIM"),
    "arg_download_kiwix": _m("descarga kiwix-serve aunque haya uno", "download kiwix-serve even if there is one",
                             "télécharge kiwix-serve même s'il y en a un", "scarica kiwix-serve anche se ce n'è già uno"),
    "arg_service": _m("crea un servicio (solo sin KASAII)", "create a service (only without KASAII)",
                      "crée un service (seulement sans KASAII)", "crea un servizio (solo senza KASAII)"),
    "arg_no_service": _m("(por compatibilidad; no hace nada)", "(for compatibility; does nothing)",
                         "(pour compatibilité ; ne fait rien)", "(per compatibilità; non fa nulla)"),
    "arg_yes": _m("sin preguntas (y sin navegador)", "no questions (and no browser)", "sans questions (et sans navigateur)",
                  "senza domande (e senza browser)"),
    "arg_no_browser": _m("solo terminal, sin abrir el navegador", "terminal only, do not open the browser",
                         "terminal uniquement, sans ouvrir le navigateur", "solo terminale, senza aprire il browser"),
    "arg_gui": _m("abre la interfaz web aunque no detecte escritorio", "open the web interface even without a desktop",
                  "ouvre l'interface web même sans bureau détecté", "apre l'interfaccia web anche senza desktop"),
    "arg_status": _m("muestra qué hay instalado", "show what is installed", "affiche ce qui est installé", "mostra cosa è installato"),
    "arg_uninstall": _m("borra la carpeta y los servicios", "delete the folder and the services",
                        "supprime le dossier et les services", "elimina la cartella e i servizi"),
    "arg_keep_zim": _m("al desinstalar, conserva los ZIM", "when uninstalling, keep the ZIMs",
                       "à la désinstallation, conserve les ZIM", "durante la disinstallazione, conserva gli ZIM"),
    "arg_home": _m("carpeta de destino exacta (la usa KASAII; también KASAII_TARGET)",
                   "exact target folder (used by KASAII; also KASAII_TARGET)",
                   "dossier de destination exact (utilisé par KASAII ; aussi KASAII_TARGET)",
                   "cartella di destinazione esatta (la usa KASAII; anche KASAII_TARGET)"),
    "sum_setup": _m("La Wikipedia se elige y se descarga en la configuración inicial (pestaña ⚙ del panel 📚 de KASAII)",
                    "Wikipedia is chosen and downloaded in the first-time setup (⚙ tab of the KASAII 📚 panel)",
                    "La Wikipédia se choisit et se télécharge lors de la configuration initiale (onglet ⚙ du panneau 📚 de KASAII)",
                    "La Wikipedia si sceglie e si scarica nella configurazione iniziale (scheda ⚙ del pannello 📚 di KASAII)"),
    "arg_ui_lang": _m("idioma de los mensajes (es, en, fr, it)", "language of the messages (es, en, fr, it)",
                      "langue des messages (es, en, fr, it)", "lingua dei messaggi (es, en, fr, it)"),

    # ------------------------------------------------------------------ interfaz web del instalador (terminal)
    "ui_browser_url": _m("🌐 Instalador en el navegador: {url}", "🌐 Installer in the browser: {url}",
                         "🌐 Installateur dans le navigateur : {url}", "🌐 Installer nel browser: {url}"),
    "ui_answer_there": _m("   Contesta las preguntas en esa pestaña. Si no se ha abierto, copia la dirección.",
                          "   Answer the questions in that tab. If it did not open, copy the address.",
                          "   Répondez aux questions dans cet onglet. S'il ne s'est pas ouvert, copiez l'adresse.",
                          "   Rispondi alle domande in quella scheda. Se non si è aperta, copia l'indirizzo."),
    "ui_browser_failed": _m("   No se pudo abrir el navegador: las preguntas se harán aquí en la terminal.",
                            "   Could not open the browser: the questions will be asked here in the terminal.",
                            "   Impossible d'ouvrir le navigateur : les questions seront posées ici, dans le terminal.",
                            "   Impossibile aprire il browser: le domande verranno fatte qui nel terminale."),
    "ui_no_port": _m("⚠️  No hay puerto libre para la interfaz web; se sigue en la terminal.",
                     "⚠️  No free port for the web interface; continuing in the terminal.",
                     "⚠️  Aucun port libre pour l'interface web ; on continue dans le terminal.",
                     "⚠️  Nessuna porta libera per l'interfaccia web; si continua nel terminale."),
    "ui_waiting": _m("❓ {title} → esperando tu respuesta en el navegador…", "❓ {title} → waiting for your answer in the browser…",
                     "❓ {title} → en attente de votre réponse dans le navigateur…", "❓ {title} → in attesa della tua risposta nel browser…"),
    "ui_yes_default": _m("S/n", "Y/n", "O/n", "S/n"),
    "ui_no_default": _m("s/N", "y/N", "o/N", "s/N"),
    "ui_choose": _m("   Elige número: ", "   Choose a number: ", "   Choisissez un numéro : ", "   Scegli un numero: "),
    "ui_bar": _m("{done} de {total} · faltan {left}", "{done} of {total} · {left} left", "{done} sur {total} · reste {left}",
                 "{done} di {total} · mancano {left}"),
    "ui_downloaded": _m("{size} descargados", "{size} downloaded", "{size} téléchargés", "{size} scaricati"),
}
