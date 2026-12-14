# Stojak biurkowy 2-poziomowy V2: Teenage Engineering OP-1 Field + OP-XY (z Decksaverami)

Parametryczny, lekki (`239,6 g` PLA) i w pełni stabilny stojak dwupoziomowy zaprojektowany pod **Bambu Lab P1S** (`256 × 256 × 256 mm`), klejony **cyjanoakrylem (CA)** bez śrub, wyposażony w **wyklejane filcem opory boczne (lewo + prawo)** oraz podwójną kratownicę.

## Najważniejsze cechy wersji V2

- **Oszczędność 47,6% filamentu względem V1 (`457,5 g` → `239,6 g` PLA)** przy **większym zapasie stabilności**:
  - `11 mm` boki z podwójną kratownicą (duże okno tylne + okno przednie na kable), smukłe belki L-profilowe (`14 × 9,5 mm`), ustawienia druku `3 obrysy / 15% gyroid`.
  - Przesunięcie obu poziomów o `6 mm` w przód nad dłuższą podstawą `249 mm` zwiększyło margines przeciw wywróceniu nawet w skrajnym teście z pustym dolnym piętrem (`+15,3 mm` vs `+11,6 mm` w V1)!
- **Pozytywna blokada boczna (lewo + prawo) bez rysowania i bez zasłaniania portów**:
  - Tylne belki półek (`04_bar_lower_rear`, `06_bar_upper_rear`) mają pełną szerokość **`303 mm`** (wchodzą z góry w mechaniczne siodła U obu boków i mają własne ograniczniki boczne z fazą prowadzącą `45°`):
    - **Prześwit między warstwami `1 mm` filcu**: **`291,0 mm`** — mieści Decksaver `DS-PC-OP1XY` (`290 mm`) z zapasem `0,5 mm/stronę`, a gołemu syntezatorowi (`288 mm`) daje maks. `±1,5 mm` luzu bez kontaktu metal–PLA.
    - **Lewy tylny opór narożny (`6,5 mm` ponad filc, `u = 94..108 mm`)**: przyjmuje siłę wpinania wtyków USB-C / jack z prawej strony; z dala od przedniego pitchbendu OP-XY.
    - **Prawy tylny opór narożny (`5,5 mm` ponad filc, `u = 97..108 mm`)**: zgodnie z oficjalnymi schematami TE, w prawym górnym (tylnym) rogu jest więcej pustej ścianki (`~18–20 mm` do `Audio OUT`) niż w prawym dolnym rogu (`15 mm` do wystającego włącznika `POWER`). Opór zatrzymuje wyjazd w prawo i centruje Decksaver, zostawiając **`8,5–10,4 mm` luzu za grubą wtyczką `Ø10 mm`** oraz całkowicie wolny włącznik `POWER` z przodu.
- **Pełna zamienność pięter (`15°` dół / `30°` góra) i pełna kompatybilność z Decksaverem**:
  - Oba poziomy mieszczą zamiennie **OP-1 Field** (`589 g`) i **OP-XY** (`900 g`), również z założonymi pokrywami **Decksaver `DS-PC-OP1XY`** (`290 × 105 × 27 mm`).
  - Głębokość gniazda między filcami: **`107 mm`** (`105 mm` Decksaver + `2 mm` luzu); dolny Decksaver zdejmuje się pionowo do góry bez wyjmowania syntezatora.
- **Zero zasłaniania pitchbendu i portów (`0,0 mm³` kolizji)**:
  - **Pitchbend OP-XY**: przedni ogranicznik na obu poziomach zaczyna się dopiero `84 mm` od lewej krawędzi (`X = -60 mm`).
  - **Porty I/O i przełącznik POWER**: wszystkie gniazda 3,5 mm, USB-C i wystający przełącznik zasilania po prawej stronie są w 100% otwarte.
- **Złącza klejone CA (bez śrub)**:
  - 3 belki (`lower_front`, `upper_front`, `base_rear`) wchodzą czopami `6,7 mm` w ślepe gniazda `7,0 mm` (zewnętrzne ścianki boków pozostają gładkie, `4,0 mm` pełnego materiału).
  - 2 pełnoszerokościowe belki tylne `303 mm` wpadają z góry w otwarte **siodła U** z tylnym progiem blokującym i dwoma samocentrującymi wypustkami opierającymi się o wewnętrzne ścianki boków.

---

## Ustawienia druku na Bambu Lab P1S

Wszystkie 7 plików w [`out/parts/`](out/parts/) jest **już ułożonych na płasko w docelowej orientacji druku** (w tym tylne belki `303 mm` obrócone o `45°` po przekątnej!) i ma **`0,0 mm²` nawisów > 45° — drukowanie 100% BEZ PODPÓR**.

| Plik STL / STEP | Wymiary na stole P1S [mm] | Orientacja / Płyta P1S | Masa PLA [g] |
|---|---:|---|---:|
| `01_cheek_left.stl` | `133,1 × 249,0 × 11,0` | Płyta 1 (gniazda CA i siodła U do góry) | `50,2 g` |
| `02_cheek_right.stl` | `133,1 × 249,0 × 11,0` | Płyta 1 (obrócona 180° naprzemiennie z lewym bokiem) | `51,2 g` |
| `04_bar_lower_rear.stl` | `227,1 × 227,1 × 17,0` | Płyta 2 (gotowe `45°` po przekątnej!) | `34,9 g` |
| `06_bar_upper_rear.stl` | `227,1 × 227,1 × 17,0` | Płyta 2 (równolegle obok `04`, lub osobno) | `34,9 g` |
| `03_bar_lower_front.stl` | `235,4 × 19,5 × 18,0` | Płyta 3 (na płasko) | `25,3 g` |
| `05_bar_upper_front.stl` | `235,4 × 19,5 × 18,0` | Płyta 3 (identyczna z `03`) | `25,3 g` |
| `07_bar_base_rear.stl` | `235,4 × 15,0 × 10,0` | Płyta 3 (do góry dnem — wnęki silikonowe u góry) | `17,8 g` |
| **RAZEM (V2)** | **3 płyty robocze P1S** | **0 podpór · 7/7 watertight** | **`239,6 g`** |

### Zalecane parametry w Bambu Studio
- **Filament**: PLA lub PLA+ (np. Bambu PLA Matte / Tough / PLA+)
- **Dysza / warstwa**: `0,4 mm` / wysokość warstwy **`0,20 mm`**
- **Obrysy (Wall loops)**: **`3`**
- **Wypełnienie**: **`15% Gyroid`**
- **Górne / dolne warstwy pełne**: `5 / 5`
- **Podpory**: **WYŁĄCZONE (None)**
- **Brim**: na płycie Textured PEI nie wymagany (przy gładkiej płycie można dodać 3 mm *Outer brim* na długich belkach przeciw podwijaniu końców).

---

## Montaż (klejenie cyjanoakrylem) i wyklejanie filcu / silikonu

### 1. Przymiarka na sucho (*dry-fit*) — OBOWIĄZKOWO przed klejeniem!
1. Wsuń 3 belki z czopami (`03`, `05`, `07`) w ślepe gniazda jednego boku. **Uwaga**: wycięcie pod pitchbend na belkach przednich (`03`/`05`) musi trafić po stronie **LEWEGO boku `01_cheek_left`** (tego bez przedniego progu!).
2. Nałóż drugi bok i postaw ramę na równym blacie.
3. Włóż z góry obie tylne belki `303 mm` (`04`, `06`) w siodła U — dłuższy i wyższy lewy opór (`6,5 mm`) musi być po stronie **LEWEGO boku**, a krótszy prawy (`5,5 mm`) po stronie **PRAWEGO boku**; wewnętrzne wypustki samocentrujące powinny gładko oprzeć się o wewnętrzne ścianki boków.

### 2. Klejenie cyjanoakrylem (CA)
- Użyj **gęstego lub żelowego cyjanoakrylu (CA Gel / Medium)** — idealnie wypełnia luz `0,15 mm/stronę`.
- Sklej najpierw 3 belki czopowe (`03`, `05`, `07`) między oboma bokami, ustaw ramę płasko na blacie (sprawdź geometrię i brak kołysania), a następnie nałóż żel CA w oba siodła U i wciśnij z góry tylne belki `04` i `06`, dociskając je równomiernie przez 5 minut.

### 3. Wyklejenie samoprzylepnym filcem `1 mm` (góra — styk ze sprzętem)
Wystarczy 1 arkusz A4 samoprzylepnego filcu o grubości `1 mm`. Dotnij paski:
- **Półki na bokach (4 szt.)**: `11 × 94 mm` (na górne krawędzie boków przed tylną belką)
- **Półka na tylnych belkach (2 szt.)**: `13 × 291 mm` (ciągły pasek na całej szerokości między bocznymi oporami!)
- **Wewnętrzne ścianki przednich ograniczników (2 szt.)**: `7 × 182 mm` (od `X = -60` do końca prawego boku)
- **Wewnętrzne ścianki tylnych ograniczników (2 szt.)**: `6 × 291 mm`
- **Lewy tylny opór boczny (2 szt.)**: `6 × 13 mm` (wewnętrzna ścianka przy `X = -146,5`)
- **Prawy tylny opór boczny (2 szt.)**: `5 × 10 mm` (wewnętrzna ścianka przy `X = +146,5`)

### 4. Podkładki antypoślizgowe pod spód (8 wnęk `15 × 8,5 × 1 mm`)
- **WAŻNE**: na spód stojaka **nie przyklejaj filcu** (ślizga się na blacie!).
- W 8 dolnych wnękach (po 3 w każdym boku + 2 w belce `07_bar_base_rear`) wklej standardowe **samoprzylepne odbojniki silikonowe / gumowe** (`Ø8–10 mm` lub prostokąty `15 × 8 mm`, grubość `1,5–2,0 mm`). Podnoszą one zapas przeciw poślizgowi z `0,86×` (gołe PLA) do **`2,40×`**.

---

## Podsumowanie weryfikacji inżynierskiej (`simulate.py` — V1 vs V2)

| Test / Symulacja | V1 (`457,5 g`) | **V2 (`239,6 g`, -47,6%)** | Status |
|---|---|---|---|
| Kolizja B-Rep: syntezatory + pitchbend + realne wtyki TE / Decksavery | `0,0 / 0,0 mm³` | **`0,0 / 0,0 mm³`** | PASS |
| Drukowalność 7 części na Bambu P1S (`<= 250 mm`, nawisy >45°) | 7/7 OK, `0,0 mm²` | **7/7 watertight, `0,0 mm²`** | PASS |
| Stabilność A (OP-XY dół, OP-1F góra + 20 N prostopadle do 30°) | Kąt `60,3°`, CoP `+47,4 mm`, `F_tip = 67,0 N` | **Kąt `58,2°`, CoP `+54,2 mm`, `F_tip = 87,8 N` (~9 kg), `SF poślizgu = 2,40×`** | PASS |
| Stabilność B (odwrócony: cięższy OP-XY góra + 20 N) | Kąt `54,8°`, CoP `+38,5 mm`, `F_tip = 58,2 N` | **Kąt `56,7°`, CoP `+44,7 mm`, `F_tip = 76,0 N` (~7,7 kg)** | PASS |
| Stabilność C (oba urządzenia + oba Decksavery, `2,21 kg`) | Kąt `54,8°`, CoM `+116,3 mm` | **Kąt `55,9°`, CoM `+121,7 mm`, `F_tip = 100,7 N`** | PASS |
| Stabilność D (skrajny: **puste dolne piętro**, tylko OP-XY na górze + 20 N) | Kąt `40,7°`, CoP `+11,6 mm`, `F_tip = 29,7 N` | **Kąt `41,0°`, CoP `+15,3 mm`, `F_tip = 35,9 N`, MuJoCo: `0,04°` przechyłu** | PASS |
| Nacisk pionowy na wystającą prawą krawędź (`X = +138 mm`) | `F_tip = 168,5 N` | **`F_tip = 129,0 N` (~13,2 kg)** | PASS |
| 3D FEA statyczne (CalculiX `C3D10`, `44,6 N` w tym **`12 N` boczne w lewy opór**) | `0,045 mm`, `0,46 MPa`, `SF_Z = 48,3×` | **Max ugięcie `0,267 mm`, sztywność `167 N/mm`, max VM `1,27 MPa`, `SF_XY = 35,3×`, `SF_Z = 17,3×`** | PASS |
| 3D FEA modalne (1. częstotliwość własna) | `f1 = 314,6 Hz` | **`f1 = 186,0 Hz`** (zero pływania / rezonansu) | PASS |

### Jak odtworzyć pliki i symulacje

```bash
python3 projects/op_dual_stand/design.py
python3 projects/op_dual_stand/simulate.py
```
