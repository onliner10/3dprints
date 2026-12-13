# 3D Prints — Środowisko CAD, FEA i symulacji druku 3D

Repozytorium skonfigurowane pod parametryczne projektowanie wydruków 3D (FDM), automatyczną kontrolę drukowalności, symulacje stabilności / wywracania, analizę wytrzymałościową 3D FEA oraz bezekranowe rendery kontrolne.

## Zainstalowane narzędzia

| Obszar | Narzędzia | Zastosowanie |
|---|---|---|
| **CAD parametryczny (B-Rep)** | `build123d` (OCCT 8.0), `bd-warehouse`, `ezdxf` | Projektowanie modeli z zaokrągleniami, żebrami, gwintami, insertami termicznymi i śrubami M3/M4; eksport `STEP`, `STL`, `3MF`, `DXF` |
| **CAD (CSG)** | `openscad` CLI | Alternatywne modelowanie / obsługa plików `.scad` |
| **Walidacja siatki i slicing** | `trimesh`, `manifold3d`, `shapely`, `prusa-slicer` CLI | Kontrola szczelności (watertight), dopasowania do stołu drukarki, wykrywanie nawisów (>45° / >60°), cięcie G-code, szacowanie czasu i masy filamentu (g) |
| **Symulacja stabilności i wywracania** | `cadlab.stability`, `mujoco-core` | Wielokąt podparcia (Z=0), środek ciężkości (stojak + urządzenia), środek parcia (CoP/ZMP) pod naciskiem palca/przycisku, dokładna siła graniczna wywracania, współczynnik poślizgu + dynamiczna symulacja kontaktu 3D w MuJoCo |
| **Analiza wytrzymałościowa 3D FEA** | `gmsh` (`C3D10`), `calculix-ccx`, `meshio`, `scikit-fem` | Siatkowanie objętościowe z `STEP`, statyczne ugięcie i sztywność (mm, N/mm), naprężenia von Misesa (MPa), współczynnik bezpieczeństwa w XY oraz **międzywarstwowo w osi Z**, częstotliwości drgań własnych (modalne) |
| **Wizualizacja bezekranowa** | `pyvista`, `xvfb`, `matplotlib`, `librsvg2-bin` | Widoki 2×2 (izometria/przód/bok/góra), mapy nawisów, mapy 3D naprężeń/ugięć FEA, wykresy wielokąta podparcia |

## Struktura repozytorium

- `.agents/environment.json` & `scripts/setup-env.sh` — automatyczna, idempotentna instalacja środowiska w nowych sesjach chmurowych
- `.agents/skills/cad-3dprint/SKILL.md` — standardowy proces projektowania i weryfikacji wydruków 3D
- `cadlab/` — pakiet pomocniczy Python:
  - `cadlab.materials` — baza materiałów FDM (`PLA`, `PLA+`, `PETG`, `ABS`, `ASA`, `PA-CF`, `TPU 95A`) z uwzględnieniem anizotropii warstw Z i współczynników dla wypełnienia/obrysów
  - `cadlab.printability` — `check_mesh`, `estimate_slice` (PrusaSlicer)
  - `cadlab.stability` — `analyze_stability`, `max_force_before_tip_n`, `simulate_mujoco_stability`
  - `cadlab.fea` — `run_static_fea`, `run_modal_fea` (Gmsh + CalculiX)
  - `cadlab.render` — `render_multiview`, `render_overhangs`, `render_fea`, `render_stability`
- `projects/` — katalog na przyszłe projekty wydruków 3D
- `tests/test_cadlab.py` — zautomatyzowany zestaw testów inżynierskich (w tym walidacja FEA z teorią belki Eulera–Bernoulliego)

## Uruchomienie instalacji i testów

```bash
bash scripts/setup-env.sh
pytest -v
```
