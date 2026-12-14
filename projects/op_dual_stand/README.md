# Stojak biurkowy 2-poziomowy V3 (Sculpted): Teenage Engineering OP-1 Field + OP-XY (z Decksaverami)

Estetyczny, rzeźbiony stojak dwupoziomowy inspirowany butikowymi stojakami z drewna orzechowego — zaprojektowany od podstaw pod **100% bezpodporowy druk FDM na Bambu Lab P1S** (`256 × 256 × 256 mm`), klejony **cyjanoakrylem (CA)** na ukrytych złączach wpust–wypust (`282,9 g` PLA).

## Najważniejsze cechy wersji V3

- **Estetyka rzeźbionej kołyski z „lewitującym” łukiem (bez widocznych kratownic i śrub)**:
  - `12 mm` rzeźbione boki o gładkich, nieprzerwanych ściankach zewnętrznych (`4,5 mm` pełnego materiału nad ślepymi gniazdami CA), z zaokrąglonymi rogami kołysek, smukłą wygiętą tylną nogą i wysokim łukiem pod spodem (estetyczne prowadzenie kabli).
  - Świetnie wygląda w **Bambu PLA Wood (Black Walnut / Rosewood)** lub **Bambu PLA Matte (Dark Brown / Charcoal)**.
- **Zewnętrzne boki w `1 mm` filcu = 4-narożnikowa blokada prawo/lewo bez rysowania**:
  - Prześwit między filcami na wewnętrznych ściankach boków to dokładnie **`291,0 mm`** (`293 mm` PLA minus `2 × 1 mm` filcu):
    - **Decksaver `DS-PC-OP1XY` (`290 mm`)** wpada czysto między boki z luzem `0,5 mm/stronę` i zdejmuje się pionowo do góry bez wyjmowania dolnego syntezatora.
    - Gołe **OP-1 Field / OP-XY (`288 mm`)** mają maks. `±1,5 mm` luzu, nie przesuwają się przy wpinaniu/wypinaniu kabli i dotykają wyłącznie miękkiego filcu.
  - Szeroki rozstaw podstawy **`317 × 248 mm`** (boki na zewnątrz sprzętu) sprawia, że syntezatory nie wystają poza bazę — **nie da się ich przewrócić na bok naciskiem z góry (`F_tip = ∞`)**!
- **Zero zasłaniania portów, włącznika `POWER` ani pitchbendu (`0,0 mm³` kolizji)**:
  - **Prawy bok (`02_cheek_right`)**: zachowuje pasujące zaokrąglone rogi z przodu (`7 mm` przed włącznikiem `POWER`) i z tyłu (`8,5–10,4 mm` za gniazdem `Audio OUT`), a cały pas środkowy (`u = 13,5..94 mm`) opada głęboko poniżej obudowy (`w = -4,5 mm`) — 100% swobodny dostęp do przełącznika zasilania, USB-C i wszystkich gniazd 3,5 mm.
  - **Pitchbend OP-XY**: przedni ogranicznik na obu poziomach zaczyna się dopiero `84 mm` od lewej krawędzi (`X = -60 mm`).
  - **Otwarty spód**: nie zasłania pasywnego radiatora basowego na spodzie **OP-1 Field** i pozwala urządzeniom stać na ich 4 fabrycznych nóżkach na filcowych belkach.

---

## Ustawienia druku na Bambu Lab P1S — 100% BEZ PODPÓR

Wszystkie 7 plików w [`out/parts/`](out/parts/) jest **już ułożonych płasko w docelowej orientacji druku** (w tym 5 schowanych belek `307 mm` fabrycznie obróconych o `45°` po przekątnej!) i ma dokładnie **`0,0 mm²` nawisów > 45° — PODPORY WYŁĄCZONE**.

| Plik STL / STEP | Wymiary na stole P1S [mm] | Orientacja / Płyta P1S | Masa PLA [g] |
|---|---:|---|---:|
| `01_cheek_left.stl` | `148,9 × 248,0 × 12,0` | Płyta 1 (gładka strona na stole, 5 gniazd CA do góry) | `64,7 g` |
| `02_cheek_right.stl` | `148,9 × 248,0 × 12,0` | Płyta 1 (obrócona 180° obok lewego boku, lub osobna płyta) | `57,6 g` |
| `03_bar_lower_front.stl` | `222,7 × 222,3 × 20,0` | Płyta 2 (gotowe `45°` po przekątnej!) | `34,0 g` |
| `04_bar_lower_rear.stl` | `222,7 × 222,7 × 19,5` | Płyta 2 (równolegle obok `03`, łącznie ~`242 × 242 mm`) | `35,9 g` |
| `05_bar_upper_front.stl` | `222,7 × 222,3 × 20,0` | Płyta 3 (równolegle z `06`, gotowe `45°`) | `34,0 g` |
| `06_bar_upper_rear.stl` | `222,7 × 222,7 × 19,5` | Płyta 3 (gotowe `45°`) | `35,9 g` |
| `07_bar_base_rear.stl` | `222,0 × 222,0 × 10,5` | Płyta 4 (lub dołożona na wolne miejsce, gotowe `45°`) | `20,7 g` |
| **RAZEM (V3)** | **3–4 płyty robocze P1S** | **0 podpór · 7/7 watertight** | **`282,9 g`** |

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

| Test / Symulacja | V1 (`457,5 g`) | **V3 Sculpted (`282,9 g`, -38,2%)** | Status |
|---|---|---|---|
| Kolizja B-Rep: syntezatory + pitchbend + realne wtyki TE / Decksavery | `0,0 / 0,0 mm³` | **`0,0 / 0,0 mm³`** | PASS |
| Drukowalność 7 części na Bambu P1S (`<= 250 mm`, nawisy >45°) | 7/7 OK, `0,0 mm²` | **7/7 watertight, `0,0 mm²` (0 podpór!)** | PASS |
| Stabilność A (OP-XY dół, OP-1F góra + 20 N prostopadle do 30°) | Kąt `60,3°`, CoP `+47,4 mm`, `F_tip = 67,0 N` | **Kąt `57,2°`, CoP `+53,4 mm`, `F_tip = 82,8 N` (~8,4 kg), `SF poślizgu = 2,43×`** | PASS |
| Stabilność B (odwrócony: cięższy OP-XY góra + 20 N) | Kąt `54,8°`, CoP `+38,5 mm`, `F_tip = 58,2 N` | **Kąt `56,0°`, CoP `+44,1 mm`, `F_tip = 71,9 N` (~7,3 kg)** | PASS |
| Stabilność C (oba urządzenia + oba Decksavery, `2,25 kg`) | Kąt `54,8°`, CoM `+116,3 mm` | **Kąt `55,1°`, CoM `+121,6 mm`, `F_tip = 94,6 N`** | PASS |
| Stabilność D (skrajny: **puste dolne piętro**, tylko OP-XY na górze + 20 N) | Kąt `40,7°`, CoP `+11,6 mm`, `F_tip = 29,7 N` | **Kąt `40,7°`, CoP `+15,1 mm`, `F_tip = 34,8 N`, MuJoCo: `0,04°` przechyłu** | PASS |
| Nacisk pionowy na boczną krawędź sprzętu (`X = +138 mm`) | `168,5 N` | **`∞ N` (boki szersze niż sprzęt!)** | PASS |
| 3D FEA statyczne (CalculiX `C3D10`, `44,6 N` w tym **`12 N` boczne**) | `0,045 mm`, `SF_Z = 48,3×` | **Max ugięcie `0,397 mm`, sztywność `112 N/mm`, max VM `1,32 MPa`, `SF_XY = 34,1×`, `SF_Z = 16,7×`** | PASS |
| 3D FEA modalne (1. częstotliwość własna) | `f1 = 314,6 Hz` | **`f1 = 164,7 Hz`** (zero pływania / rezonansu) | PASS |

### Jak odtworzyć pliki i symulacje

```bash
python3 projects/op_dual_stand/design.py
python3 projects/op_dual_stand/simulate.py
```
