# Balanced fixed-effects factorial ANOVA

A Streamlit application adapted from the supplied fixed_balanced_anova_1.py script. The classical marginal-cell SS calculation and recursive interaction decomposition are preserved. All effects are fixed and all interactions are included. No mixed model functionality.

## Deploy on Streamlit Community Cloud

1. Create a public repository at https://github.com/new (e.g. `fixed-factorial-anova`). Initialize with a README so the `main` branch exists.
2. In the repository, choose **Add file > Upload files**. Upload `app.py`, `anova_engine.py`, `requirements.txt`, and this `README.md` to the root, replacing the starter README if needed. Commit directly to `main`.
3. Open https://share.streamlit.io/ and connect GitHub if necessary (workspace menu > Connect GitHub account).
4. Choose **Create app > Yup, I have an app**. Repository: your username/repository; Branch: `main`; Main file path: `app.py`. Choose Python 3.12 in advanced settings if available. No secrets needed.
5. Deploy. Check the built-in example first. Share the resulting `.streamlit.app` URL once public access is verified.

Official deployment guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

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
