# Sorting 100 inputs in 25 layers

Four extra comparisons save two parallel steps. Our two 100-input sorting networks use **exactly the same final 507 comparisons**. The difference comes from when the first part of the network makes each wire available.

| Inputs | Comparisons | Depth | Network |
| ---: | ---: | ---: | --- |
| 100 | 1,031 | **25** | [Sort_100_1031_25.json](results/Sort_100_1031_25.json) |
| 100 | **1,027** | 27 | [Sort_100_1027_27.json](results/Sort_100_1027_27.json) |
| 96 | 967 | 24 | [Sort_96_967_24.json](results/Sort_96_967_24.json) |

Each circuit passes a full SAT check. These are constructions with verified sizes and depths. We make no claim of priority or optimality.

## When can the merge begin?

A sorting network runs the same sequence of comparisons on every input. Each comparison puts the smaller value on the lower-numbered wire. Comparisons on separate wires can run in parallel, and **depth** counts how many parallel steps the network takes.

Start by sorting four columns of 25 values each. A column has 13 even ranks and 12 odd ranks, counting from zero. Across four columns that gives two groups of 52 and 48 wires. We merge each group separately, then join the two results.

```text
Four sorted columns      Intermediate mergers      Final join

4 × 13 even ranks ─────► 52 wires · 217 comparisons ─┐
                                                    ├─► 97 comparisons ─► 100 outputs
4 × 12 odd ranks  ─────► 48 wires · 193 comparisons ─┘
```

The merger alone takes 14 layers. The faster column sorter takes 13. Why does the complete network take only 25?

Look at the first comparison in the merger. Wires 0 and 2 both hold their column minima by layer 7, so they can be compared in layer 8. Meanwhile, wires 48 and 50 are still busy sorting the middle of their columns. Each comparison can start as soon as its own two wires are free.

| Column sorter | Wires 0 and 2 ready | Wires 48 and 50 ready | Depth if all columns finish first | Actual depth |
| --- | ---: | ---: | ---: | ---: |
| 130 comparisons | 7 | 15 | 15 + 14 = 29 | **27** |
| 131 comparisons | 7 | 13 | 13 + 14 = 27 | **25** |

Both designs benefit from overlapping the stages. Switching all four columns to the faster sorter costs one extra comparison per column. The merger can then use the middle wires two layers earlier.

## How SAT helped design the merger

During the search we isolated a 16-wire part of the 52-wire merger. Its outer rows were available before its middle rows. We asked a SAT solver to choose comparator positions subject to the wire arrival times, a finishing deadline and the required outputs for every allowed binary input.

The solver found a 23-comparison circuit. Its first two layers show how it uses the head start.

```text
Layer 1     (3, 12)
Layer 2     (2, 3)    (12, 13)
```

These are local wire numbers. Wires 4 through 11 can keep working on the previous stage throughout both layers.

For 96 inputs we use four 24-input sorters and two copies of the 48-wire merger. The final join takes 93 comparisons, giving 4 × 122 + 2 × 193 + 93 = 967.

## Verify the circuits

Use Python 3.10 or later. From the repository root on Linux or macOS, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 audit.py
python3 audit.py --width 96
```

The first audit checks both 100-input networks. The second checks the 96-input network. Expect three lines ending in `inversion formula UNSAT`.

[The checker](audit.py) reads the wire count (`N`), comparator count (`L`), depth (`D`) and ordered list of zero-based pairs (`nw`). It recomputes the size and depth, then asks a SAT solver whether **any binary input** produces a 1 immediately followed by a 0. Here the circuit is fixed and the input is unknown.

Why does that prove correctness for arbitrary ordered values? If two outputs were out of order, a threshold separating them would turn them into a 1 followed by a 0. Applying that threshold before or after a comparison gives the same result. So any failure would also have a binary witness.

## Acknowledgments

We started from [gen740’s 100-input construction](https://github.com/gen740/sort/blob/main/Sort_100_1025_28.json), reusing its four-column layout, 130-comparison column sorters and final join. The 24-input and faster 25-input sorters come from [Bert Dobbelaere’s SorterHunter](https://github.com/bertdobbelaere/SorterHunter/tree/master/Networks/Sorters). See also the [SortForge grid merger](https://github.com/sortforge/sortforge/blob/ee56ffc54d3c01e831dd446a7a3c6887c7933ec9/records/sorting/M4_C4_13_150_8.json) used in the reference design and the [third-party notices](NOTICES.txt).
