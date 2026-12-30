# Page specifications

One file per **implemented** route. Source of truth is the dispatch object in `app.js:1247-1259`
and `const nav` at `app.js:135`.

| File                   | Route           | Density     | Primary persona          |
| ---------------------- | --------------- | ----------- | ------------------------ |
| `01-home.md`           | `#home`         | standard    | All — orientation        |
| `02-companies.md`      | `#companies`    | standard    | P1 researcher            |
| `03-company-detail.md` | `#company/<id>` | standard    | P1 researcher            |
| `04-products.md`       | `#products`     | **relaxed** | P2 consumer              |
| `05-product-detail.md` | `#product/<id>` | **relaxed** | P2 consumer              |
| `06-claims.md`         | `#claims`       | standard    | P3 evidence investigator |
| `07-reports.md`        | `#reports`      | standard    | P1 / P4                  |
| `08-provinces.md`      | `#provinces`    | standard    | P4 policy researcher     |
| `09-quality.md`        | `#quality`      | standard    | All — methodology        |
| `10-not-found.md`      | unmatched hash  | standard    | All                      |

**Not specified, deliberately.** Consumption Observatory (Module 3) and AI Assistant (Module 6)
are **descoped** in `docs/SCOPE.md`; Knowledge Graph is a sidebar label with **no route**. None
is restored here. The rail keeps `Đã loại khỏi phạm vi` / `Một phần` exactly as today.

Every spec assumes MASTER.md Revision 2. Figures shown in wireframes are **illustrative of
shape**; AC-21 forbids hardcoding any of them.
