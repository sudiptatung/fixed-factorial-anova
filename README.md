# Balanced fixed-effects factorial ANOVA

A Streamlit application adapted from the supplied fixed_balanced_anova_1.py script. The classical marginal-cell SS calculation and recursive interaction decomposition are preserved. All effects are fixed and all interactions are included. No mixed model functionality.

## Usage and scope

Select built-in example data or upload an `.xlsx` or `.csv`. Choose the response and the categorical fixed factors, then check **Run ANOVA**. Download the numeric results as Excel. The example gives SS(Diet)=312.5, SS(Sex)=84.5, SS(Diet:Sex)=0.5, Error SS=20, Total SS=417.5, Error df=4. F values: 62.5, 16.9, 0.1.

The design must be complete and balanced, with at least 2 observations per cell and 2 levels per factor. Classical F-tests assume independent errors, normality and equal variance. No random factors, repeated measures, unbalanced designs, nesting or continuous covariates. Initial limits: 8 factors, 50,000 rows, 10 MB file. Uploaded data are processed server-side; avoid confidential data. No actual data files need to be committed to GitHub.

## Optional local use

Python 3.12 recommended. In the project directory run `python -m pip install -r requirements.txt` then `python -m streamlit run app.py`.

## Files

- `app.py`: Web interface, input and export.
- `anova_engine.py`: statistical calculations and validation.
- `requirements.txt`: dependencies installed by Streamlit.
- `README.md`: instructions.
