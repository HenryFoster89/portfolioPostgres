# PostgreSQL — Guida pratica per chi conosce già SQL

Conosci già `SELECT`, `JOIN`, `GROUP BY`, `WHERE`. Questa guida copre tutto quello che è **diverso o aggiuntivo** in PostgreSQL rispetto a SQL generico.

---

## Indice

1. [Identificatori e case sensitivity](#1-identificatori-e-case-sensitivity)
2. [Tipi di dato principali](#2-tipi-di-dato-principali)
3. [Funzioni per date](#3-funzioni-per-date)
4. [COALESCE e NULLIF](#4-coalesce-e-nullif)
5. [FILTER — aggregati condizionali](#5-filter--aggregati-condizionali)
6. [Window functions](#6-window-functions)
7. [CTE — Common Table Expressions](#7-cte--common-table-expressions)
8. [Aggregati avanzati](#8-aggregati-avanzati)
9. [GENERATE_SERIES](#9-generate_series)
10. [EXPLAIN e EXPLAIN ANALYZE](#10-explain-e-explain-analyze)
11. [psql — comandi da terminale](#11-psql--comandi-da-terminale)
12. [Errori frequenti in questo progetto](#12-errori-frequenti-in-questo-progetto)

---

## 1. Identificatori e case sensitivity

In PostgreSQL i nomi **non quotati** vengono convertiti automaticamente in minuscolo.

```sql
-- Questi due sono identici:
SELECT orderdate FROM venduto;
SELECT ORDERDATE FROM VENDUTO;
-- entrambi cercano "orderdate" e "venduto" (minuscolo)
```

Se le tabelle o le colonne sono state create con lettere maiuscole (come in questo progetto), **devi usare le doppie virgolette**:

```sql
-- SBAGLIATO — PostgreSQL cerca "venduto" e "orderdate", non esistono
SELECT OrderDate FROM Venduto;

-- GIUSTO — le doppie virgolette preservano il case esatto
SELECT "OrderDate" FROM "Venduto";
```

> **Regola pratica:** se hai creato le tabelle con nomi misti (come `MasterCustomer`), usa sempre le doppie virgolette nel SQL.

---

## 2. Tipi di dato principali

| Tipo PostgreSQL | Equivalente generico | Note |
|---|---|---|
| `INTEGER` / `INT` | INT | 32-bit |
| `BIGINT` | BIGINT | 64-bit |
| `NUMERIC(p, s)` | DECIMAL(p, s) | Precisione esatta, per soldi |
| `TEXT` | VARCHAR senza limite | Preferito in PostgreSQL |
| `VARCHAR(n)` | VARCHAR(n) | Limite esplicito |
| `DATE` | DATE | Solo data, no ora |
| `TIMESTAMP` | DATETIME | Data + ora, no timezone |
| `TIMESTAMPTZ` | — | Data + ora con timezone |
| `BOOLEAN` | BIT / TINYINT | `TRUE` / `FALSE` |
| `SERIAL` | AUTO_INCREMENT | Sequenza automatica |
| `JSONB` | — | JSON binario indicizzabile |

```sql
-- Casting esplicito: due sintassi equivalenti
SELECT '2024-01-15'::DATE;
SELECT CAST('2024-01-15' AS DATE);

-- NUMERIC per calcoli monetari
SELECT ROUND(123.456::NUMERIC, 2);  -- 123.46
```

---

## 3. Funzioni per date

### Estrarre parti di una data

```sql
-- Estrarre anno, mese, giorno
SELECT
    EXTRACT(YEAR  FROM "OrderDate") AS anno,
    EXTRACT(MONTH FROM "OrderDate") AS mese,
    EXTRACT(DAY   FROM "OrderDate") AS giorno
FROM "Venduto";

-- Alternativa più compatta
SELECT DATE_PART('year', "OrderDate") AS anno
FROM "Venduto";
```

### Troncare una data al mese (o anno, settimana...)

```sql
-- DATE_TRUNC — restituisce un TIMESTAMP troncato all'inizio del periodo
SELECT DATE_TRUNC('month', "OrderDate") AS primo_del_mese
FROM "Venduto";
-- 2024-03-15 → 2024-03-01 00:00:00

-- Utile per raggruppare per mese:
SELECT
    DATE_TRUNC('month', "OrderDate") AS mese,
    SUM("SaleValue")                 AS fatturato
FROM "Venduto"
GROUP BY 1
ORDER BY 1;
```

### Formattare una data come stringa

```sql
-- TO_CHAR — converte DATE/TIMESTAMP in stringa con formato personalizzato
SELECT TO_CHAR("OrderDate", 'YYYY-MM')   AS mese_testo,   -- '2024-03'
       TO_CHAR("OrderDate", 'DD/MM/YYYY') AS data_it,     -- '15/03/2024'
       TO_CHAR("OrderDate", 'Month YYYY') AS leggibile    -- 'March    2024'
FROM "Venduto";
```

### Differenza tra date

```sql
-- In giorni (PostgreSQL restituisce un INTEGER)
SELECT "ShipmentDate" - "OrderDate" AS giorni_consegna
FROM "Venduto";

-- Con AGE() — restituisce un INTERVAL
SELECT AGE("ShipmentDate", "OrderDate") AS tempo_consegna
FROM "Venduto";
-- risultato: '5 days' o '1 mon 3 days'

-- Aggiungere giorni/mesi a una data
SELECT "OrderDate" + INTERVAL '30 days' AS scadenza
FROM "Venduto";

SELECT "OrderDate" + INTERVAL '1 month' AS mese_dopo
FROM "Venduto";
```

---

## 4. COALESCE e NULLIF

### COALESCE — sostituisce NULL con un valore di default

```sql
-- Restituisce il primo valore non-NULL della lista
SELECT COALESCE("QuantitySold", 0)       AS qty,
       COALESCE("SaleValue",    0.00)    AS valore
FROM "Venduto";

-- Usato spesso dopo un LEFT JOIN per evitare NULL nelle somme
SELECT
    m."MaterialName",
    COALESCE(SUM(v."SaleValue"), 0) AS fatturato_reale
FROM "MasterMaterial" m
LEFT JOIN "Venduto" v ON m."MaterialID" = v."MaterialID"
GROUP BY m."MaterialName";
```

### NULLIF — restituisce NULL se due valori sono uguali

```sql
-- Evita divisione per zero:
SELECT
    "ActualQty",
    "BudgetQty",
    "ActualQty" / NULLIF("BudgetQty", 0) AS achievement_ratio
FROM v_budget_vs_actual;
-- Se BudgetQty = 0, NULLIF restituisce NULL → la divisione restituisce NULL (non errore)
```

---

## 5. FILTER — aggregati condizionali

Invece di fare più subquery o CASE WHEN dentro una SUM, puoi filtrare direttamente sull'aggregato:

```sql
-- Modo classico con CASE WHEN
SELECT
    SUM(CASE WHEN "Region" = 'North' THEN "SaleValue" ELSE 0 END) AS nord,
    SUM(CASE WHEN "Region" = 'South' THEN "SaleValue" ELSE 0 END) AS sud
FROM v_sales;

-- Modo PostgreSQL con FILTER (più leggibile)
SELECT
    SUM("SaleValue") FILTER (WHERE "Region" = 'North') AS nord,
    SUM("SaleValue") FILTER (WHERE "Region" = 'South') AS sud
FROM v_sales;
```

---

## 6. Window functions

Le window functions calcolano un valore **per ogni riga** usando un insieme di righe correlate (la "finestra"), senza collassare il risultato come `GROUP BY`.

### Sintassi base

```sql
funzione() OVER (
    PARTITION BY colonna_raggruppamento   -- opzionale: divide in gruppi
    ORDER BY     colonna_ordinamento      -- opzionale: definisce l'ordine
)
```

### ROW_NUMBER — numero progressivo

```sql
-- Numerare le vendite per cliente, dalla più recente
SELECT
    "CustomerID",
    "SaleID",
    "OrderDate",
    ROW_NUMBER() OVER (
        PARTITION BY "CustomerID"
        ORDER BY "OrderDate" DESC
    ) AS rn
FROM "Venduto";
```

### RANK e DENSE_RANK — classifica con pari merito

```sql
-- Top materiali per fatturato (ex aequo gestito diversamente)
SELECT
    "MaterialName",
    SUM("SaleValue") AS fatturato,
    RANK()       OVER (ORDER BY SUM("SaleValue") DESC) AS rank_con_gap,
    DENSE_RANK() OVER (ORDER BY SUM("SaleValue") DESC) AS rank_senza_gap
FROM v_sales
GROUP BY "MaterialName";
-- RANK:       1, 2, 2, 4 (salta il 3 dopo il pareggio)
-- DENSE_RANK: 1, 2, 2, 3 (non salta)
```

### SUM/AVG cumulativi

```sql
-- Fatturato cumulato mese per mese
SELECT
    "OrderMonth",
    SUM("SaleValue")                                          AS fatturato_mese,
    SUM(SUM("SaleValue")) OVER (ORDER BY "OrderMonth")        AS fatturato_cumulato
FROM v_sales
GROUP BY "OrderMonth"
ORDER BY "OrderMonth";
```

### LAG e LEAD — riga precedente / successiva

```sql
-- Confronto con il mese precedente
SELECT
    "OrderMonth",
    SUM("SaleValue")                                            AS fatturato,
    LAG(SUM("SaleValue")) OVER (ORDER BY "OrderMonth")         AS mese_precedente,
    SUM("SaleValue") - LAG(SUM("SaleValue")) OVER (
        ORDER BY "OrderMonth"
    )                                                           AS delta
FROM v_sales
GROUP BY "OrderMonth"
ORDER BY "OrderMonth";
```

---

## 7. CTE — Common Table Expressions

Una CTE (`WITH`) è una query temporanea che puoi riusare nella query principale. Rende il codice molto più leggibile rispetto alle subquery annidate.

```sql
-- Sintassi base
WITH nome_cte AS (
    SELECT ...
)
SELECT * FROM nome_cte;
```

### Esempio: top 10 clienti per fatturato

```sql
WITH fatturato_clienti AS (
    SELECT
        "CustomerID",
        SUM("SaleValue") AS totale
    FROM "Venduto"
    GROUP BY "CustomerID"
)
SELECT
    fc.totale,
    mc."CustomerName",
    mc."Region"
FROM fatturato_clienti fc
JOIN "MasterCustomer" mc ON fc."CustomerID" = mc."CustomerID"
ORDER BY fc.totale DESC
LIMIT 10;
```

### CTE multiple (concatenate)

```sql
WITH
-- Step 1: fatturato per materiale
fatturato AS (
    SELECT "MaterialID", SUM("SaleValue") AS totale
    FROM "Venduto"
    GROUP BY "MaterialID"
),
-- Step 2: solo i materiali sopra la media
sopra_media AS (
    SELECT "MaterialID", totale
    FROM fatturato
    WHERE totale > (SELECT AVG(totale) FROM fatturato)
)
SELECT
    sm.totale,
    mm."MaterialName",
    mm."Category"
FROM sopra_media sm
JOIN "MasterMaterial" mm ON sm."MaterialID" = mm."MaterialID"
ORDER BY sm.totale DESC;
```

---

## 8. Aggregati avanzati

### STRING_AGG — concatena stringhe in un gruppo

```sql
-- Lista dei materiali per categoria, separati da virgola
SELECT
    "Category",
    STRING_AGG("MaterialName", ', ' ORDER BY "MaterialName") AS materiali
FROM "MasterMaterial"
GROUP BY "Category";
```

### ARRAY_AGG — raccoglie valori in un array

```sql
-- Array degli ID ordine per ogni cliente
SELECT
    "CustomerID",
    ARRAY_AGG("OrderID" ORDER BY "OrderDate") AS ordini
FROM "Ordinato"
GROUP BY "CustomerID";
```

### PERCENTILE_CONT — percentili (mediana, quartili)

```sql
-- Mediana e 90° percentile del valore ordine
SELECT
    PERCENTILE_CONT(0.5)  WITHIN GROUP (ORDER BY "OrderValue") AS mediana,
    PERCENTILE_CONT(0.9)  WITHIN GROUP (ORDER BY "OrderValue") AS p90
FROM "Ordinato";
```

---

## 9. GENERATE_SERIES

Genera una sequenza di valori. Utile per creare calendari o riempire buchi nelle serie temporali.

```sql
-- Sequenza di date (ogni giorno di gennaio 2024)
SELECT generate_series(
    '2024-01-01'::DATE,
    '2024-01-31'::DATE,
    '1 day'::INTERVAL
) AS giorno;

-- Sequenza di mesi (come VARCHAR YYYY-MM)
SELECT TO_CHAR(generate_series(
    '2023-01-01'::DATE,
    '2024-12-01'::DATE,
    '1 month'::INTERVAL
), 'YYYY-MM') AS mese;
```

### Uso pratico: riempire mesi senza vendite

```sql
-- Tutti i mesi del 2024, anche quelli senza fatturato
WITH mesi AS (
    SELECT TO_CHAR(gs, 'YYYY-MM') AS mese
    FROM generate_series('2024-01-01'::DATE, '2024-12-01'::DATE, '1 month') gs
)
SELECT
    m.mese,
    COALESCE(SUM(v."SaleValue"), 0) AS fatturato
FROM mesi m
LEFT JOIN "Venduto" v ON TO_CHAR(v."OrderDate", 'YYYY-MM') = m.mese
GROUP BY m.mese
ORDER BY m.mese;
```

---

## 10. EXPLAIN e EXPLAIN ANALYZE

Mostrano il **piano di esecuzione** della query: come PostgreSQL intende recuperare i dati.

```sql
-- EXPLAIN: mostra il piano stimato (non esegue la query)
EXPLAIN
SELECT * FROM "Venduto" WHERE "CustomerID" = 'C001';

-- EXPLAIN ANALYZE: esegue davvero e mostra i tempi reali
EXPLAIN ANALYZE
SELECT * FROM "Venduto" WHERE "CustomerID" = 'C001';
```

**Cosa leggere nell'output:**

| Termine | Significato |
|---|---|
| `Seq Scan` | Scansione sequenziale (lenta su tabelle grandi) |
| `Index Scan` | Usa un indice (veloce) |
| `Hash Join` / `Merge Join` | Tipo di JOIN usato |
| `cost=X..Y` | Costo stimato (unità arbitrarie) |
| `rows=N` | Righe stimate |
| `actual time=X..Y` | Tempo reale in ms (solo con ANALYZE) |

```sql
-- Versione leggibile in formato JSON o testo
EXPLAIN (ANALYZE, FORMAT TEXT, BUFFERS)
SELECT * FROM v_sales LIMIT 100;
```

---

## 11. psql — comandi da terminale

Una volta connesso con `psql "connection-string"`:

| Comando | Descrizione |
|---|---|
| `\l` | Lista database |
| `\dt` | Lista tabelle |
| `\dv` | Lista view |
| `\d nome_tabella` | Struttura di tabella/view |
| `\d+ nome_tabella` | Struttura estesa (con commenti) |
| `\x` | Attiva/disattiva output espanso (righe verticali) |
| `\timing` | Mostra il tempo di ogni query |
| `\i file.sql` | Esegue un file SQL |
| `\copy ... TO/FROM` | Import/export CSV (client-side) |
| `\q` | Esci |

```bash
# Eseguire un file SQL dalla shell (non da psql)
psql "$NEON_DATABASE_URL" -f sql/views/v_sales.sql

# Eseguire una query inline dalla shell
psql "$NEON_DATABASE_URL" -c "SELECT COUNT(*) FROM \"Venduto\";"
```

---

## 12. Errori frequenti in questo progetto

### Errore: tabella non trovata

```
ERROR: relation "venduto" does not exist
```

**Causa:** il nome è stato creato come `"Venduto"` (maiuscola) ma scritto senza virgolette.

```sql
-- SBAGLIATO
SELECT * FROM Venduto;

-- GIUSTO
SELECT * FROM "Venduto";
```

### Errore: colonna ambigua dopo JOIN

```
ERROR: column reference "MaterialID" is ambiguous
```

**Causa:** la colonna esiste in più tabelle.

```sql
-- SBAGLIATO
SELECT "MaterialID" FROM "Venduto" JOIN "MasterMaterial" USING (...);

-- GIUSTO: specifica la tabella
SELECT v."MaterialID" FROM "Venduto" v JOIN "MasterMaterial" m ON v."MaterialID" = m."MaterialID";
```

### Errore: divisione per zero

```
ERROR: division by zero
```

**Soluzione:** usa `NULLIF` sul denominatore (vedi [sezione 4](#4-coalesce-e-nullif)).

### Attenzione: ROUND su INTEGER

```sql
-- ROUND(integer, 2) non funziona — devi castare a NUMERIC
SELECT ROUND(123, 2);          -- errore in PostgreSQL
SELECT ROUND(123::NUMERIC, 2); -- OK → 123.00
```

### Attenzione: confronto tra DATE e VARCHAR

```sql
-- "BudgetMonth" è VARCHAR(7), "OrderDate" è DATE
-- NON puoi confrontarli direttamente:
WHERE "BudgetMonth" = "OrderDate"  -- errore di tipo

-- Devi usare TO_CHAR per convertire la data:
WHERE "BudgetMonth" = TO_CHAR("OrderDate", 'YYYY-MM')
```
