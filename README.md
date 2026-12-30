# 100-Input Sorting Networks in 25 and 27 Layers

A **sorting network** sorts its inputs using a fixed sequence of compare-and-swap operations called *comparators*. Each comparator puts the smaller value on the lower-numbered wire. The sequence is the same for every input.

We measure a network by its **size** (the number of comparators) and its **depth** (the number of parallel layers). Comparators on disjoint wires can run in the same layer.

This repository contains three verified sorting networks for **100 inputs** and **96 inputs**.

| Inputs | Comparators (Size) | Layers (Depth) | Circuit |
| ---: | ---: | ---: | --- |
| 100 | 1,031 | **25** | [Sort_100_1031_25.json](results/Sort_100_1031_25.json) |
| 100 | **1,027** | 27 | [Sort_100_1027_27.json](results/Sort_100_1027_27.json) |
| 96 | 967 | **24** | [Sort_96_967_24.json](results/Sort_96_967_24.json) |

## Claim

Our 100-input networks sort in **25 layers with 1,031 comparators** and **27 layers with 1,027 comparators**. Together with two networks from [gen740/sort](https://github.com/gen740/sort), they illustrate a size–depth trade-off. Each step down the table costs two comparators and saves one layer.

| Comparators | Depth | Source |
| ---: | ---: | --- |
| **1,025** | 28 | [gen740/sort](https://github.com/gen740/sort/blob/main/Sort_100_1025_28.json) |
| **1,027** | 27 | **This repo** ([Sort_100_1027_27.json](results/Sort_100_1027_27.json)) |
| **1,029** | 26 | [gen740/sort](https://github.com/gen740/sort/blob/main/Sort_100_1029_26.json) |
| **1,031** | **25** | **This repo** ([Sort_100_1031_25.json](results/Sort_100_1031_25.json)) |

These four circuits form a **Pareto frontier** within this comparison. None beats another on one measure while matching or improving on the other. We make no claim of global optimality.

For comparison, a straightforward construction sorts two halves in parallel and combines them with [Batcher’s odd-even merge](https://doi.org/10.1145/1468075.1468121). Using two [50-input sorters](https://bertdobbelaere.github.io/sorting_networks_extended.html#N50L387D18) followed by a seven-layer merge takes 25 layers and `2 × 387 + 287 = 1,061` comparators. Our 25-layer network saves **30 comparators**. For 96 inputs, two [48-input sorters](https://bertdobbelaere.github.io/sorting_networks_extended.html#N48L373D17) followed by a seven-layer merge take 24 layers and `2 × 373 + 273 = 1,019` comparators. Our 24-layer network saves **52 comparators**.

All three circuits pass [SAT verification](#verify-the-circuits) with unrestricted binary inputs.

> [!NOTE]
> **AI attribution and project status**
>
> I used AI tools, mainly `gpt-6.3-astra` in Codex, for this work. Codex proposed experiments, wrote and ran the search and verification programs, and helped draft this write-up. I haven’t reviewed everything yet. I’ll add more details, construction scripts, and proofs as I review the work.

---

## Building on Prior Work

Our starting point was [gen740/sort](https://github.com/gen740/sort). We reuse its four-column layout, the split into 52 and 48 wires, the five-comparator row sorters, the 12-comparator grid merger (`CELL12`), and the final 97-comparator join. The [original construction](https://github.com/gen740/sort#readme) also used SAT with wire arrival constraints to select `CELL12`.

Several earlier results underpin the design.

- [Ken Batcher’s 1968 paper](https://doi.org/10.1145/1468075.1468121) introduced odd-even merging. Later work by Van Voorhis, Drysdale and Young, and Lee and Batcher extended this approach to merging multiple sorted sequences.
- [Bert Dobbelaere’s tables](https://bertdobbelaere.github.io/sorting_networks_extended.html) and [SorterHunter](https://github.com/bertdobbelaere/SorterHunter) provide the 24- and 25-input column sorters used here.
- [SortForge](https://github.com/sortforge/sortforge) provides the [13-row grid merger](https://github.com/sortforge/sortforge/blob/ee56ffc54d3c01e831dd446a7a3c6887c7933ec9/records/sorting/M4_C4_13_150_8.json) and the [96-input network](https://github.com/sortforge/sortforge/blob/ee56ffc54d3c01e831dd446a7a3c6887c7933ec9/records/sorting/Sort_96_959_28.json) from which gen740 took the 85-comparator join.
- We drew on [Young Merge](https://github.com/Syed-ghaffar/young-merge) when studying lower bounds on the number of comparators needed for small grid mergers.

### What we changed

Our 25-layer network uses the same 131-comparator column sorters as [gen740’s 26-layer network](https://github.com/gen740/sort/blob/main/Sort_100_1029_26.json). We changed two parts of the merge. Together, the changes save one layer at a cost of two comparators.

1. **Starting the 16-wire merger early.** A comparator can run as soon as both its wires are ready. Each column’s maximum is ready at layer 5 and its minimum at layer 7, while some middle positions take 13 layers. We used a SAT solver to design a 23-comparator circuit (`EARLY16`) whose first two layers use only the outer rows. This lets sorting and merging overlap.
2. **Joining four groups in four layers.** We replaced the five-layer joins with four-layer joins that repeat a pattern of comparisons across the groups. The comparator counts stay the same at 93 on the 52-wire side and 85 on the 48-wire side. We also use the 48-wire design twice in the 96-input network.

---

## How the 25-Layer, 100-Input Network Works

At a high level, `Sort_100_1031_25.json` sorts 100 wires as four columns of 25, splits them by row parity into two independent groups (52 even ranks and 48 odd ranks), merges each group separately, and interleaves the two results at the end. The layer ranges overlap because each comparison starts as soon as its wires are ready.

| Stage | Comparators | Active Layers | Source |
| --- | ---: | :---: | --- |
| 1. Four 25-input column sorters (`4 × 131`) | 524 | 1–13 | Dobbelaere (`SorterHunter`) |
| 2. Sort all 25 rows of 4 (`13 × 5` even + `12 × 5` odd) | 125 | 6–16 | Standard 4-wire sorter |
| 3. Mini-grid mergers (`EARLY16` + `7 × CELL12`) | 107 | 10–19 | This work (`EARLY16`) + `gen740` (`CELL12`) |
| 4. 4-layer periodic-sweep joins (`93` even + `85` odd) | 178 | 17–23 | This work |
| 5. Final odd-even cleanup join | 97 | 21–25 | `gen740` |
| **Total** | **1,031** | **25** | |

### Step by step

1. **Sort four columns of 25 (layers 1–13).** Each column uses Dobbelaere’s [131-comparator sorter](https://github.com/bertdobbelaere/SorterHunter/blob/master/Networks/Sorters/Sort_25_131_13.json). Number the positions in each sorted column from 0 (the minimum) to 24 (the maximum).

2. **Split by rank and sort each row (layers 6–16).** Each column has 13 even ranks and 12 odd ranks. This gives us two grids, each four columns wide. We number the rows within each grid starting at zero. In the even grid, row 12 holds the column maxima and starts sorting at layer 6. Row 0 holds the minima and starts at layer 8. Each row sorter uses five comparators over three layers. Its outer wires are ready after two layers. Sorting the rows preserves column order, leaving both grids sorted along both axes.

3. **Group rows by their remainder modulo four (layers 10–19).** Within each grid, put rows 0, 4, 8, and so on in the first group, rows 1, 5, 9, and so on in the second, and similarly for the other two groups. We call these groups *buckets*.
   - In the **48-wire grid**, all four buckets contain three rows each. We sort each bucket with `CELL12`, which uses 12 comparators in four layers. Its first comparator uses only outer wires, so it can run during the last layer of row sorting. All four buckets finish by layer 19.
   - In the **52-wire grid**, three buckets use `CELL12`. The remaining bucket contains four rows, so we use `EARLY16` to finish it by layer 19 as well.

4. **Merge the four sorted buckets in each grid (layers 17–23).** For binary inputs, any zeros in a column come before all its ones. Distributing those positions cyclically among four buckets gives each bucket nearly the same number of zeros, with a difference of at most one per column. The four-layer joins exploit this bound to produce two sorted lists by layer 23.

5. **Finish the odd-even merge (layers 21–25).** For binary inputs, each original column contributes either the same number of zeros to both lists or one extra zero to the even list. Across four columns, the even list can therefore have up to four extra zeros. Interleave the lists and compare each odd-list entry with the even-list entry two positions ahead, then one position ahead. These two passes use 48 comparisons each. One final comparison on wires `(97, 98)` brings the total to 97.

### How `EARLY16` fits into the schedule

The largest bucket contains rows 0, 4, 8, and 12 of the even grid. These correspond to ranks 0, 8, 16, and 24 in the original columns. Our 16-wire merger takes six layers on its own. If it waited for all 16 wires to be ready at layer 16, it would finish at layer 22, three layers after the other buckets.

Here is when each wire finishes row sorting in `Sort_100_1031_25`. Wire numbers in this table and the schedule below are local to the bucket.

| Local wires | Even-grid row | Original rank | Layer when each wire is ready |
| --- | ---: | ---: | --- |
| 0–3 | 0 | 0 (minima) | 9, 10, 10, 9 |
| 4–7 | 4 | 8 | 15, 16, 16, 15 |
| 8–11 | 8 | 16 | 15, 16, 16, 15 |
| 12–15 | 12 | 24 (maxima) | 7, 8, 8, 7 |

We asked a Boolean satisfiability (SAT) solver to choose comparisons that would sort all **70** binary 4 × 4 grids whose rows and columns are already ordered. We gave it six layers and left the already sorted minimum and maximum untouched. Only the outer rows were available for the first two layers. The outer wires of the middle rows became available for the third layer, and the inner wires for the fourth.

The solver found a **23-comparator** circuit. Placing each comparison as early as possible in the full network gives the following schedule.

```text
Layer 10:  (3, 12)                                         # outer rows only (rows 0 & 12)
Layer 11:  (2, 3) (12, 13)                                 # outer rows only
           ── middle rows finish column sort (13) and row sort (15–16) ──
Layer 16:  (1, 4) (3, 8) (7, 12) (11, 14)                  # middle-row outer wires (ready 15)
Layer 17:  (2, 3) (5, 7) (6, 9)  (8, 10) (12, 13)          # middle-row inner wires (ready 16)
Layer 18:  (2, 4) (3, 5) (6, 8)  (7, 9)  (10, 12) (11, 13)
Layer 19:  (3, 4) (5, 6) (7, 8)  (9, 10) (11, 12)          # ties CELL12 at layer 19
```

The first two layers of `EARLY16` run while the columns are still being sorted. At layer 16, the circuit can also use the outer wires of the middle rows, even as those rows finish sorting. That lets the entire bucket finish at layer 19.

The 507-comparator merger has depth 14 on its own. Overlapping it with the column sorters leaves only 12 layers after the columns finish, giving **13 + 12 = 25 layers** in total.

### The other two circuits

- **[100 inputs, 1,027 comparators, 27 layers](results/Sort_100_1027_27.json)**. We keep the same 507-comparator merger and use four [130-comparator, 15-layer column sorters](https://bertdobbelaere.github.io/sorting_networks_extended.html#N25L130D15). The size is `4 × 130 + 507 = 1,027` and the depth is `15 + 12 = 27`.
- **[96 inputs, 967 comparators, 24 layers](results/Sort_96_967_24.json)**. We use four copies of [Dobbelaere’s 24-input sorter](https://github.com/bertdobbelaere/SorterHunter/blob/master/Networks/Sorters/Sort_24_122_12.json). Both grids have 12 rows, so we use the 193-comparator, 48-wire merger twice. A 93-comparator join completes the network. The size is `4 × 122 + 2 × 193 + 93 = 967` and the depth is `12 + 12 = 24`.

---

## Verify the Circuits

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run this command from the repository root to check all three networks.

```sh
uv run --project verifier verifier/verify.py results/*.json
```

Expect three lines ending in `inversion formula UNSAT`. The [verifier guide](verifier/README.md) explains how to check your own networks and generate independently checkable LRAT certificates.

### How verification works

[verify.py](verifier/verify.py) reads the wire count (`N`), optional comparator count (`L`), optional depth (`D`), and ordered list of zero-based wire pairs (`nw`). It recomputes the size and depth, then uses [PySAT](https://pysathq.github.io/) to ask [CaDiCaL](https://github.com/arminbiere/cadical) whether any binary input produces a 1 immediately followed by a 0 in the output.

The **zero-one principle** explains why binary inputs suffice. Suppose two adjacent outputs were out of order. Use the larger value as a threshold, mapping every value below it to 0 and everything else to 1. The two outputs become 1 and 0. Applying the threshold before or after a comparison gives the same result, so thresholding the original input would produce a binary counterexample. An `UNSAT` result rules out every such counterexample and establishes correctness for all totally ordered inputs.

---

## Acknowledgments and Notices

Thanks to [gen740](https://github.com/gen740/sort), [Bert Dobbelaere](https://github.com/bertdobbelaere/SorterHunter), [SortForge](https://github.com/sortforge/sortforge), and [Young Merge](https://github.com/Syed-ghaffar/young-merge) for sharing their work. See [NOTICES.txt](NOTICES.txt) for third-party license notices.
