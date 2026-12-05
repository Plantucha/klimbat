# Figures

The figures of the four papers are drawn by one script from pooled numbers typed from the tables of the
papers. It reads no data file.

```bash
python papers/figs/make_figures.py        # needs matplotlib; writes the PNG files into papers/figs/
```

or `python reproducibility/reproduce.py --paper P --figures`. Another version of matplotlib can give
another PNG file for the same picture.