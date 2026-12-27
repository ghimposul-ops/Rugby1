# Rugby de buzunar: cum lucrăm în repo-ul ăsta

Jocul e al lui Mihuț. Răzvan (razvanbb.ro) l-a adaptat pentru razvanbb.ro/jocuri/rugby. De acum amândoi lucrează pe **aceeași versiune**, cea din acest repo.

## Fișierele

| Fișier | Ce e |
|---|---|
| `index.html` | **Versiunea master.** Jocul întreg, într-un singur fișier. Toate modificările se fac aici. |
| `index 3.html` | Versiunea originală a lui Mihuț, din care a pornit `index.html`. Se păstrează ca istorie; nu se mai modifică. |
| `sunete/*.mp3` | Sunetele publicului folosite în joc, făcute de noi din cod (vezi mai jos). |
| `sunete/rugby-sunete.py` | Programul care generează sunetele (Python, numpy, scipy). |

## Fluxul de lucru

1. Înainte de orice modificare: `git pull`. Celălalt a putut lucra între timp.
2. Lucrezi în `index.html`. Fă commit-uri mici, cu mesaje clare în română, care spun ce s-a schimbat în joc (de exemplu „Placajul de ultim moment: șansă mai mică pentru aripi”).
3. La fiecare modificare crești versiunea din meniu: textul `· v2026.12.25d` din `<p class="ver">`. Pui data zilei și o literă: a, b, c… pentru modificările din aceeași zi.
4. Lucrezi **direct pe `main`**: commit și `git push origin main` după fiecare modificare terminată. Nu faci ramuri separate și nici pull request-uri, chiar dacă sesiunea pornește pe o ramură nouă (atunci treci pe `main` înainte să lucrezi). Fără force-push. Fără să ștergi fișiere sau istorie. Dacă push-ul e refuzat pentru că între timp a lucrat și celălalt, faci `git pull --rebase` și încerci din nou.
5. Răzvan preia `index.html` pe site (razvanbb.ro/jocuri/rugby). Ce e în `main` ajunge pe site după ce îl verifică el.

## Regulile jocului pe site

Aceleași pentru toate jocurile de pe razvanbb.ro/jocuri. Te rog să le respecți la fiecare modificare.

- **Un singur fișier HTML**, fără biblioteci externe și fără cereri pe internet. Jocul trebuie să meargă offline. Singura excepție e fontul Google din `<head>`, pe care site-ul îl înlocuiește cu o copie locală.
- **Două limbi, română și engleză.** Orice text afișat (butoane, mesaje, ajutor) intră în tabelul `I18N` (`ro` și `en`). Comentariile meciului intră în `SAY` (tot `ro` și `en`). Nu scrie texte direct în cod. În română echipele se numesc „echipa în roșu”: `{A}`/`{D}` la nominativ, `{Ag}`/`{Dg}` la genitiv („a echipei în roșu”).
- **Merge pe orice ecran:** telefon vertical (390×844) și orizontal (844×390), telefoane mici (320×480), tabletă, desktop. Se ține cont de marginile iPhone-ului (`env(safe-area-inset-*)`). Funcția `layout()` potrivește terenul pe ecran.
- **Nimic nu acoperă terenul cât se joacă.** Mesajele stau în `#info` (deasupra), comentariul în `#cap`, butoanele în `#bar` (dedesubt). Pe ecran lat, toate stau lângă teren.
- **Pauza oprește tot.** Orice se întâmplă „mai târziu” în joc (mutarea calculatorului, repornirea după eseu, grămada) se programează cu `later(fn, ms)`, nu cu `setTimeout`. `later` merge pe ceasul jocului, care stă pe loc la pauză.
- **Norocul trece prin `R()`, nu prin `Math.random()`.** Așa e în toată logica jocului: pase, placaje, lovituri, margini, grămezi, deciziile calculatorului. La meciul zilei, `R` e același pentru toată lumea. `Math.random()` rămâne doar pentru sunete și pentru alegerea replicilor comentatorului.
- **Salvarea:** meciul se salvează în `localStorage`, cu cheile `rugby:*`, la începutul fiecărei ture a jucătorului (`saveGame()`). Orice câmp nou salvat trebuie verificat în `savedGame()`, iar dacă formatul se schimbă, crești `v`. Un fișier salvat stricat nu trebuie să blocheze jocul.
- **Meciul zilei:** o repriză, scorul trimis e `50 + (punctele tale − punctele calculatorului)`, iar clasamentul de pe site depinde de asta. Nu schimba scorul sau durata fără să vorbești cu Răzvan.
- **Blocurile generate:** ce e între `<!-- daily:begin -->` și `<!-- daily:end -->` (meciul zilei) și între `<!-- zh:begin -->` și `<!-- zh:end -->` (ecranul „Cum se joacă” și zonele de atingere) vine din uneltele site-ului. Nu le modifica, cu o singură excepție: textele de ajutor din `window.ZH_CFG` (în blocul `zh`). Dacă schimbi o regulă, actualizează și explicația ei acolo, în ambele limbi, și spune asta în mesajul de commit.
- **Sunetele:** folosim doar sunetele noastre (`sunete/`, generate de `sunete/rugby-sunete.py`) sau sunete făcute direct în cod (fluierul, placajul, lovitura). **Fără înregistrări luate de pe YouTube sau de pe site-uri**, pentru că nu avem dreptul să le folosim. Un sunet cu licență liberă (de exemplu CC0 de pe Freesound) e acceptat numai cu sursa și licența trecute în `sunete/README.md`.
- **Fără nume de mărci, de producători sau de hardware** în joc. Nimic legat de Rusia.
- **Numărarea meciurilor pe site:** linia `if (!opts.saved && window.RBBStats) RBBStats('rugby');` din `startMatch()` trebuie să rămână. Pe site numără meciurile începute; în afara site-ului nu face nimic.
- **Mihuț rămâne trecut ca autor** în meniu („Joc creat de Mihuț…”).

## Sunetele publicului

Sunt în `index.html`, în obiectul `CLIPS` (MP3 mono, codat base64): `try` (uralele la eseu), `cA`–`cD` (urale), `sA` („aaah”), `sB` („oooh”), `sC` (oftatul), `mur1`/`mur2` (murmurul tribunelor, în buclă, doar cât se joacă). Le-am făcut din cod, fără nicio înregistrare: voci sintetizate (câte 60–200 deodată), aplauze, fluierături și ecoul unui stadion. Au aceeași durată, același volum și un ton asemănător cu cele din `index 3.html`, care fuseseră luate dintr-un videoclip de pe YouTube.

Ca să schimbi un sunet:

1. Modifici `sunete/rugby-sunete.py`, de exemplu numărul de voci, vocalele sau durata.
2. Rulezi `python3 rugby-sunete.py 7`. Ies fișiere `.wav` în `out/`.
3. Le transformi în MP3: `ffmpeg -i out/cA.wav -ac 1 -ar 24000 -b:a 48k cA.mp3`.
4. Pui fișierul nou în `sunete/` și înlocuiești textul base64 al sunetului respectiv în `CLIPS`.

## Cum testezi

- Deschizi `index.html` direct în browser, pe calculator și pe telefon.
- `index.html#test` expune în consolă `window.__rugby` (starea meciului, `tap(x, y)`, `kick()` …). Cu `window.__rugbyFast = 10` meciul merge de 10 ori mai repede.
- Înainte de push, joacă măcar o repriză întreagă și verifică:
  - că nu apar erori în consolă;
  - că pauza oprește meciul;
  - că „Continuă meciul” din meniu te duce exact unde ai rămas;
  - că terenul și butoanele încap la 390×844 și la 844×390.
