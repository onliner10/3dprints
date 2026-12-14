# Stojak biurkowy 2-poziomowy: Teenage Engineering OP-1 Field + OP-XY (z Decksaverami)

Parametryczny, dwupoziomowy stojak biurkowy zaprojektowany pod **Bambu Lab P1S** (`256 × 256 × 256 mm`), klejony **cyjanoakrylem (CA)** na głębokich złączach wpust–wypust z mechanicznym oparciem na progach.

## Najważniejsze cechy konstrukcyjne

- **Pełna zamienność pięter**: oba poziomy (`15°` dolny / `30°` górny) mieszczą zarówno **OP-1 Field** (`288 × 102 × 29 mm`, `589 g`), jak i **OP-XY** (`288 × 102 × 29 mm`, `900 g`).
  - *Zalecany układ*: cięższy **OP-XY na dole (`15°`)**, lżejszy **OP-1 Field na górze (`30°`)** (najniższy środek ciężkości), ale stojak został zweryfikowany także w wariancie odwrotnym oraz z pustym dolnym piętrem!
- **Kompatybilność z Decksaverem (`DS-PC-OP1XY`, `290 × 105 × 27 mm`)**:
  - Głębokość gniazda między warstwami filcu to `107 mm` (`105 mm` Decksaver + `2 mm` luzu), więc oba urządzenia stoją pewnie zarówno bez pokryw, jak i z nałożonymi Decksaverami.
  - Górne piętro cofnięte jest za tylną krawędź dolnego (`Y2_front = 129 mm` wobec tylnej krawędzi dolnego Decksavera przy `Y ≈ 119 mm`), dzięki czemu dolny Decksaver można zdejmować i zakładać pionowo do góry **bez wyjmowania syntezatora ze stojaka**.
- **Zero zasłaniania pitchbendu i portów**:
  - **Pitchbend OP-XY** (przód–lewa krawędź): przedni ogranicznik na obu poziomach zaczyna się dopiero `84 mm` od lewej krawędzi urządzenia (`X = -60 mm`), dając pełny, niezakłócony dostęp kciukiem i zero ryzyka uciskania sensora.
  - **Wszystkie złącza i włącznik zasilania** (prawa krawędź obu urządzeń): rama ma szerokość zewnętrzną `248 mm`, więc prawa krawędź syntezatorów wystaje swobodnie `20 mm` w powietrzu — zero kolizji z wtykami 3,5 mm, USB-C ani przełącznikiem zasilania.
  - **Okna kablowe w bokach**: wycięcia kratownicowe w obu bokach pozwalają estetycznie poprowadzić przewody pod stojakiem do tyłu biurka.
- **Ochrona anodowanego aluminium (1 mm filc)**:
  - Wszystkie powierzchnie styku z urządzeniami (półki, wewnętrzna ścianka przedniego ogranicznika i tylnego oporu) zostały odsunięte o dokładnie `1,0 mm` na samoprzylepny filc.
- **Złącza klejone CA (bez śrub)**:
  - 5 belek poprzecznych wchodzi czopami na głębokość `9,7 mm` w ślepe gniazda (`10,0 mm`) wewnątrz `16 mm` boków (zewnętrzne boki są gładkie, bez widocznych łączeń).
  - Luz klejowy `0,15 mm` na stronę (optymalny pod gęsty/żelowy cyjanoakryl), progi mechaniczne przenoszące obciążenia bezpośrednio na boki oraz fazy rozruchowe `0,8 mm` ułatwiające pasowanie.

---

## Ustawienia druku na Bambu Lab P1S

Wszystkie 7 plików w [`out/parts/`](out/parts/) jest **już ułożonych na płasko w docelowej orientacji druku** (bez obracania w Bambu Studio) i ma dokładnie **`0,0 mm²` nawisów > 45° — drukowanie 100% BEZ PODPÓR**.

| Plik STL / STEP | Wymiary na stole P1S [mm] | Orientacja (gotowa w pliku) | Masa PLA [g] |
|---|---:|---|---:|
| `01_cheek_left.stl` | `146,3 × 246,0 × 16,0` | Płyta 1 (gniazda CA do góry) | `100,7 g` |
| `02_cheek_right.stl` | `146,3 × 246,0 × 16,0` | Płyta 2 (gniazda CA do góry) | `102,8 g` |
| `03_bar_lower_front.stl` | `235,4 × 29,5 × 24,0` | Płyta 3 (na płasko) | `51,3 g` |
| `04_bar_lower_rear.stl` | `235,4 × 28,5 × 22,5` | Płyta 3 (na płasko) | `52,7 g` |
| `05_bar_upper_front.stl` | `235,4 × 29,5 × 24,0` | Płyta 3 (identyczna z `03`) | `51,3 g` |
| `06_bar_upper_rear.stl` | `235,4 × 28,5 × 22,5` | Płyta 3 (identyczna z `04`) | `52,7 g` |
| `07_bar_base_rear.stl` | `235,4 × 24,0 × 18,0` | Płyta 3 (do góry dnem — wnęki silikonowe u góry) | `46,1 g` |
| **RAZEM** | **3 płyty robocze P1S** | **0 podpór** | **`457,5 g`** |

### Zalecane parametry w Bambu Studio
- **Filament**: PLA lub PLA+ (np. Bambu PLA Matte / Tough / PLA+)
- **Dysza / warstwa**: `0,4 mm` / wysokość warstwy **`0,20 mm`**
- **Obrysy (Wall loops)**: **`4`** (kluczowe dla wysokiej sztywności i wytrzymałości gniazd CA)
- **Wypełnienie**: **`20% Gyroid`**
- **Górne / dolne warstwy pełne**: `5 / 5`
- **Podpory**: **WYŁĄCZONE (None)**
- **Brim**: nie wymagany (każda część ma dużą płaską powierzchnię styku ze stołem; na gładkiej płycie można ewentualnie włączyć *Outer brim only* dla belek `235 mm` przeciw podwijaniu narożników).

---

## Montaż (klejenie cyjanoakrylem) i wyklejanie filcu / silikonu

### 1. Przymiarka na sucho (*dry-fit*) — OBOWIĄZKOWO przed klejeniem!
1. Włóż wszystkie 5 belek w ślepe gniazda jednego boku (belki `03`/`05` są zamienne, `04`/`06` też; **wycięcie pod pitchbend na belkach przednich `03`/`05` musi być po stronie LEWEGO boku `01_cheek_left`** — tego bez przedniego progu!).
2. Nałóż drugi bok i sprawdź, czy całość schodzi się równo bez naprężeń oraz czy stojak leży płasko na blacie bez kołysania.
3. W razie lekkiego oporu na czopie (np. minimalna „stopa słonia”) delikatnie przeszlifuj czop papierem ściernym 220–400.

### 2. Klejenie cyjanoakrylem (CA)
- Użyj **gęstego lub żelowego cyjanoakrylu (CA Gel / Medium)** — nie spływa i idealnie wypełnia szczelinę `0,15 mm`.
- Klej najpierw wszystkie 5 czopów w gniazdach jednego boku, odczekaj ~30 s, następnie nałóż żel CA do 5 gniazd drugiego boku, nasuń go na czopy, postaw stojak na płaskim blacie i dociśnij równo (np. ściskiem stolarskim przez szmatkę lub ciężkimi książkami) przez 5–10 minut.
- Łączna powierzchnia klejenia na ścinanie to **> 5 400 mm²**, a ciężar urządzeń i nacisk dłoni przenoszą bezpośrednio progi mechaniczne boków.

### 3. Wyklejenie samoprzylepnym filcem `1 mm` (góra — styk z urządzeniami)
Potrzebny 1 arkusz A4 samoprzylepnego filcu o grubości `1 mm`. Dotnij paski:
- **Półki na bokach (4 szt.)**: `15 × 106 mm` (po jednym na każdy bok dolnego i górnego poziomu)
- **Wewnętrzne ścianki przednich ograniczników (2 szt.)**: `8 × 182 mm` (od `X = -60` do końca prawego boku)
- **Wewnętrzne ścianki tylnych ograniczników (2 szt.)**: `6,5 × 244 mm`
- *(Opcjonalnie)* dodatkowe paski `15 × 214 mm` na górnych płaszczyznach belek przednich/tylnych dla pełnego podparcia pod całą szerokością obudowy.

### 4. Podkładki antypoślizgowe pod spód (8 wnęk `16 × 11 × 1 mm`)
- **WAŻNE**: na spód stojaka (styk z biurkiem) **nie przyklejaj filcu**, ponieważ filc na gładkim blacie jest śliski!
- W 8 dolnych wnękach (po 3 w każdym boku + 2 w tylnej belce dolnej) przyklej standardowe **samoprzylepne odbojniki silikonowe / gumowe** (`Ø10–12 mm` lub prostokąty `15 × 10 mm`, grubość `1,5–2,0 mm`). Symulacja pokazała, że podnoszą one zapas przeciw poślizgowi z `0,91×` (gołe PLA) do **`2,55×`**.

---

## Podsumowanie weryfikacji inżynierskiej (`simulate.py`)

| Test / Symulacja | Wynik | Status |
|---|---|---|
| Kolizja B-Rep: stojak vs syntezatory + pitchbend + wtyki prawe | **`0,0 mm³`** | PASS |
| Kolizja B-Rep: stojak vs oba Decksavery `DS-PC-OP1XY` | **`0,0 mm³`** | PASS |
| Drukowalność 7 części na Bambu P1S (`<= 250 mm`, szczelność, nawisy >45°) | **7/7 watertight, `0,0 mm²` nawisów** | PASS |
| Stabilność A (OP-XY dół, OP-1F góra + nacisk 20 N prostopadle do 30°) | Kąt wywr. **`60,3°`**, zapas CoP **`+47,4 mm`**, `F_tip = 67,0 N` (~6,8 kg), `SF poślizgu = 2,55×` | PASS |
| Stabilność B (wariant odwrócony: cięższy OP-XY na górze + 20 N) | Kąt wywr. **`54,8°`**, zapas CoP **`+38,5 mm`**, `F_tip = 58,2 N` (~5,9 kg) | PASS |
| Stabilność C (oba urządzenia + oba Decksavery, 2,43 kg) | Kąt wywr. **`54,8°`**, zapas CoM **`+116,3 mm`** | PASS |
| Stabilność D (skrajny: **puste dolne piętro**, tylko 900 g OP-XY na górze + 20 N) | Kąt wywr. **`40,7°`**, zapas CoP **`+11,6 mm`**, `F_tip = 29,7 N`, MuJoCo: **`0,04°` przechyłu** | PASS |
| Nacisk pionowy na wystającą prawą krawędź syntezatora (`X = 138 mm`) | `F_tip = 168,5 N` (~17 kg) | PASS |
| 3D FEA statyczne (CalculiX `C3D10`, 42,9 N w tym 25 N nacisku na górne piętro) | Max ugięcie **`0,045 mm`**, sztywność **`964 N/mm`**, max von Mises **`0,46 MPa`**, `SF_XY = 98,8×`, **`SF_Z = 48,3×`** | PASS |
| 3D FEA modalne (drgania własne) | `f1 = 314,6 Hz` (brak rezonansu / „pływania” przy graniu) | PASS |

### Jak odtworzyć pliki i symulacje

```bash
python3 projects/op_dual_stand/design.py
python3 projects/op_dual_stand/simulate.py
```
