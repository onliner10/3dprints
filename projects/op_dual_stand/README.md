# Stojak biurkowy 2-poziomowy V3 (Sculpted): Teenage Engineering OP-1 Field + OP-XY (z Decksaverami)

Estetyczny, rzeźbiony stojak dwupoziomowy inspirowany butikowymi stojakami z drewna orzechowego — zaprojektowany od podstaw pod **100% bezpodporowy druk FDM na Bambu Lab P1S** (`256 × 256 × 256 mm`), klejony **cyjanoakrylem (CA)** na ukrytych złączach wpust–wypust (`282,8 g` PLA).

## Najważniejsze cechy wersji V3

- **Estetyka rzeźbionej kołyski z „lewitującym” łukiem (bez widocznych kratownic i śrub)**:
  - `12 mm` rzeźbione boki o gładkich, nieprzerwanych ściankach zewnętrznych (`4,5 mm` pełnego materiału nad ślepymi gniazdami CA), z zaokrąglonymi rogami kołysek, smukłą wygiętą tylną nogą i wysokim łukiem pod spodem (estetyczne prowadzenie kabli).
  - Świetnie wygląda w **Bambu PLA Wood (Black Walnut / Rosewood)** lub **Bambu PLA Matte (Dark Brown / Charcoal)**.
- **Zewnętrzne boki w `1 mm` filcu = 4-narożnikowa blokada prawo/lewo bez rysowania**:
  - Prześwit między filcami na wewnętrznych ściankach boków to dokładnie **`291,0 mm`** (`293 mm` PLA minus `2 × 1 mm` filcu):
    - **Decksaver `DS-PC-OP1XY` (`290 mm`)** wpada czysto między boki z luzem `0,5 mm/stronę` i zdejmuje się pionowo do góry bez wyjmowania dolnego syntezatora.
    - Gołe **OP-1 Field / OP-XY (`288 mm`)** mają maks. `±1,5 mm` luzu, nie przesuwają się przy wpinaniu/wypinaniu kabli i dotykają wyłącznie miękkiego filcu.
  - Szeroki rozstaw podstawy **`317 × 248 mm`** (boki na zewnątrz sprzętu) sprawia, że syntezatory nie wystają poza bazę — **nie da się ich przewrócić na bok naciskiem z góry (`F_tip = ∞`)**!
- **Zero zasłaniania portów (w tym bocznych kątowych kabli USB-C), włącznika `POWER` ani pitchbendu (`0,0 mm³` kolizji)**:
  - **Prawy bok (`02_cheek_right`)**: zachowuje pasujące zaokrąglone rogi z przodu (`7 mm` przed włącznikiem `POWER`) i z tyłu (`8,5–10,4 mm` za gniazdem `Audio OUT`), a cały pas portów (`u = 16,5..91,5 mm`) opada głęboko na **`w = -8,5 mm` (`15,3 mm` poniżej osi gniazd!)** — pełny luz dla bocznych kątowych wtyków USB-C, włącznika `POWER` i wtyków 3,5 mm.
  - **Pitchbend OP-XY**: przedni ogranicznik na obu poziomach zaczyna się dopiero `84 mm` od lewej krawędzi (`X = -60 mm`).
  - **Otwarty spód**: nie zasłania pasywnego radiatora basowego na spodzie **OP-1 Field** i pozwala urządzeniom stać na ich 4 fabrycznych nóżkach na filcowych belkach.

---

## Gotowe pliki do wrzucenia do Bambu Studio (Bambu Lab P1S — 0 PODPÓR!)

### Opcja A — Najprostsza: gotowe płyty `.3mf` w [`out/bambu_p1s/`](out/bambu_p1s/)
Każdy plik `.3mf` ma części **już ułożone, wycentrowane na stole `256 × 256 mm` P1S i zweryfikowane poza strefą wyłączoną noża filamentu P1S (`18 × 28 mm` w lewym przednim rogu)**, z odstępem `8,3 mm` między belkami na płytach parzystych. Przeciągnij po kolei do Bambu Studio i drukuj bez podpór:

| Plik `.3mf` (Bambu Studio) | Części na płycie | Obrys na P1S [mm] | Zapas od strefy noża `18×28` | Masa PLA [g] |
|---|---|---:|---:|---:|
| [`plate_1a_cheek_left.3mf`](out/bambu_p1s/plate_1a_cheek_left.3mf) | `01_cheek_left` (lewy rzeźbiony bok) | `248,0 × 149,4` | `+31,3 mm` | `65,8 g` |
| [`plate_1b_cheek_right.3mf`](out/bambu_p1s/plate_1b_cheek_right.3mf) | `02_cheek_right` (prawy bok z wycięciem I/O) | `248,0 × 149,4` | `+25,3 mm` | `56,6 g` |
| [`plate_2_bars_lower.3mf`](out/bambu_p1s/plate_2_bars_lower.3mf) | `03_bar_lower_front` + `04_bar_lower_rear` (`gap 8,3 mm`) | `236,8 × 236,9` | `+127,2 mm` | `69,8 g` |
| [`plate_3_bars_upper.3mf`](out/bambu_p1s/plate_3_bars_upper.3mf) | `05_bar_upper_front` + `06_bar_upper_rear` (`gap 8,3 mm`) | `236,8 × 236,9` | `+127,2 mm` | `69,8 g` |
| [`plate_4_stretcher.3mf`](out/bambu_p1s/plate_4_stretcher.3mf) | `07_bar_base_rear` (tylna rozpórka nóg) | `222,0 × 222,0` | `+142,5 mm` | `20,7 g` |
| **RAZEM (V3)** | **5 czystych płyt P1S · 7/7 watertight** | **`0,0 mm²` nawisów > 45°** | **0 kolizji ze strefą P1S** | **`282,8 g`** |

### Opcja B — Pojedyncze pliki `.step` (idealnie gładkie łuki!) i `.stl` w [`out/parts/`](out/parts/)
Jeśli chcesz mieć idealnie gładkie analityczne krzywe na rzeźbionych bokach (bez teselacji STL), możesz wrzucić do Bambu Studio pojedyncze pliki **`.step`** z [`out/parts/`](out/parts/) — wszystkie 7 części jest już ułożonych płasko w gotowej orientacji druku!

### Zalecane parametry w Bambu Studio
- **Filament**: **Bambu PLA Wood (Black Walnut)** / PLA Matte / PLA+
- **Dysza / warstwa**: `0,4 mm` / wysokość warstwy **`0,20 mm`** (przy PLA Wood dysza `0,4 mm` lub `0,6 mm`)
- **Obrysy (Wall loops)**: **`3`**
- **Wypełnienie**: **`15% Gyroid`**
- **Górne / dolne warstwy pełne**: `5 / 5`
- **Podpory**: **WYŁĄCZONE (None)** — każda część ma `0,0 mm²` nawisów > 45°!
- **Płyta**: Textured PEI (daje matową, jedwabistą fakturę na gładkich zewnętrznych bokach bez widocznych linii warstw!).

---

## Montaż (klejenie cyjanoakrylem) i wyklejanie filcu / silikonu

### 1. Przymiarka na sucho (*dry-fit*) — OBOWIĄZKOWO przed klejeniem!
1. Wsuń wszystkie 5 belek czopami `7,2 mm` w ślepe gniazda jednego boku (`03`/`05` są zamienne, `04`/`06` też; **wycięcie pod pitchbend na belkach przednich `03`/`05` musi trafić po stronie LEWEGO boku `01_cheek_left`** — tego z pełną, nieprzerwaną kołyską!).
2. Nałóż drugi bok (`02_cheek_right` z głębokim wcięciem na porty I/O) i sprawdź, czy całość stoi równo bez kołysania.

### 2. Klejenie cyjanoakrylem (CA)
- Użyj **żelowego lub średniego cyjanoakrylu (CA Gel / Medium)** — idealnie wypełnia szczelinę klejową `0,15 mm/stronę`.
- Sklej najpierw wszystkie 5 czopów w gniazdach lewego boku, następnie nałóż żel CA w 5 gniazd prawego boku, nasuń go na czopy, postaw stojak płasko na blacie i dociśnij lekko z obu stron przez 5–10 minut.

### 3. Wyklejenie samoprzylepnym filcem `1 mm` (góra + wewnętrzne boki)
Wystarczy 1 arkusz A4 samoprzylepnego filcu `1 mm`. Dotnij paski:
- **Górne płaszczyzny 4 belek półek (4 szt.)**: `11 × 291 mm` (pod fabryczne nóżki OP-1F i OP-XY)
- **Wewnętrzne ścianki przednich ograniczników (2 szt.)**: `6,5 × 205 mm` (od `X = -60` do prawego boku)
- **Wewnętrzne ścianki tylnych ograniczników (2 szt.)**: `6 × 291 mm`
- **Wewnętrzna ścianka lewego boku (2 szt.)**: `7 × 106 mm` (wzdłuż obu poziomów kołyski)
- **Wewnętrzne ścianki rogów prawego boku (4 szt.)**: tylny róg `9 × 10 mm` (2 szt.) + przedni róg `6 × 9 mm` (2 szt.)

### 4. Podkładki antypoślizgowe pod spód (4 szerokie wnęki `18 × 9,5 × 1 mm`)
- **WAŻNE**: na spód stojaka **nie przyklejaj filcu** (ślizga się na blacie!).
- W 4 narożnych wnękach (przód i tył każdego boku) wklej **samoprzylepne podkładki silikonowe/gumowe** (`18 × 9 mm` lub `Ø9–10 mm`, grubość `1,5–2,0 mm`). Podnoszą one zapas przeciw poślizgowi z `0,87×` (gołe PLA) do **`2,43×`** i dzięki 4-punktowemu podparciu stojak nigdy nie kiwa się na blacie.

---

## Podsumowanie weryfikacji inżynierskiej (`simulate.py` — V1 vs V3)

| Test / Symulacja | V1 (`457,5 g`) | **V3 Sculpted (`282,8 g`, -38,2%)** | Status |
|---|---|---|---|
| Kolizja B-Rep: syntezatory + pitchbend + kątowe USB-C + jacki / Decksavery | `0,0 / 0,0 mm³` | **`0,0 / 0,0 mm³`** | PASS |
| Drukowalność 7 części na Bambu P1S (`<= 250 mm`, nawisy >45°) | 7/7 OK, `0,0 mm²` | **7/7 watertight, `0,0 mm²` (0 podpór!)** | PASS |
| Stabilność A (OP-XY dół, OP-1F góra + 20 N prostopadle do 30°) | Kąt `60,3°`, CoP `+47,4 mm`, `F_tip = 67,0 N` | **Kąt `57,0°`, CoP `+53,3 mm`, `F_tip = 82,2 N` (~8,4 kg), `SF poślizgu = 2,43×`** | PASS |
| Stabilność B (odwrócony: cięższy OP-XY góra + 20 N) | Kąt `54,8°`, CoP `+38,5 mm`, `F_tip = 58,2 N` | **Kąt `55,9°`, CoP `+44,0 mm`, `F_tip = 71,3 N` (~7,3 kg)** | PASS |
| Stabilność C (oba urządzenia + oba Decksavery, `2,25 kg`) | Kąt `54,8°`, CoM `+116,3 mm` | **Kąt `55,0°`, CoM `+121,6 mm`, `F_tip = 93,9 N`** | PASS |
| Stabilność D (skrajny: **puste dolne piętro**, tylko OP-XY na górze + 20 N) | Kąt `40,7°`, CoP `+11,6 mm`, `F_tip = 29,7 N` | **Kąt `40,7°`, CoP `+15,0 mm`, `F_tip = 34,6 N`, MuJoCo: `0,04°` przechyłu** | PASS |
| Nacisk pionowy na boczną krawędź sprzętu (`X = +138 mm`) | `168,5 N` | **`∞ N` (boki szersze niż sprzęt!)** | PASS |
| 3D FEA statyczne (CalculiX `C3D10`, `44,6 N` w tym **`12 N` boczne**) | `0,045 mm`, `SF_Z = 48,3×` | **Max ugięcie `0,404 mm`, sztywność `110 N/mm`, max VM `1,33 MPa`, `SF_XY = 33,9×`, `SF_Z = 16,6×`** | PASS |
| 3D FEA modalne (1. częstotliwość własna) | `f1 = 314,6 Hz` | **`f1 = 165,1 Hz`** (zero pływania / rezonansu) | PASS |

### Jak odtworzyć pliki i symulacje

```bash
python3 projects/op_dual_stand/design.py
python3 projects/op_dual_stand/simulate.py
```
