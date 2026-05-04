import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math
import csv

# Simple macro model functions (toy model for demonstration)
def project_economy(
    start_year,
    years,
    gdp_base,                # in trillion NGN (nominal)
    gdp_growth_base,         # %
    inflation_base,          # %
    fx_base,                 # NGN/USD
    oil_price_base,          # USD/bbl
    oil_prod_base,           # mbpd
    fiscal_balance_base,     # % of GDP (negative = deficit)
    scenario="Baseline"
):
    """N
    Returns a list of dicts with projections for each year.
    Assumptions (very simplified for instructional purposes):
    - GDP growth adjusts by scenario drift and small oil & FX effects.
    - Inflation follows mean-reversion with scenario drift.
    - Unemployment via Okun's law: du ≈ -0.4*(real_growth - 3.0)
    - Exchange rate via PPP drift: fx_next ≈ fx*(1+inflation_diff) + risk_spread
    - Oil revenue proxy nudges GDP nominal through terms-of-trade effect.
    - Fiscal balance moves gradually toward base with scenario shocks.
    """
    # Scenario parameters
    scen = {
        "Baseline": dict(gdp_drift=0.0, infl_drift=0.0, fx_spread=25.0, oil_sensitivity=0.15, deficit_drift=0.0),
        "Optimistic": dict(gdp_drift=0.6, infl_drift=-0.7, fx_spread=5.0,  oil_sensitivity=0.25, deficit_drift=0.2),
        "Pessimistic": dict(gdp_drift=-0.7, infl_drift=1.2, fx_spread=60.0, oil_sensitivity=0.10, deficit_drift=-0.2),
    }[scenario]

    # Starting values
    year = start_year
    gdp = gdp_base
    gdp_growth = gdp_growth_base
    inflation = inflation_base
    fx = fx_base
    oil_price = oil_price_base
    oil_prod = oil_prod_base
    fiscal_balance = fiscal_balance_base  # % of GDP

    # Targets / anchors
    core_growth_anchor = 3.5  # assumed long-run real growth anchor
    infl_target = 12.0        # assumed medium-term inflation target (%)
    unemployment = 9.0        # starting point (%), illustrative

    # Sensitivities / coefficients
    okun_coeff = 0.4
    oil_ref_price = 70.0   # benchmark for terms-of-trade effect
    ppp_anchor = 0.02      # global inflation anchor (2%)
    real_to_nominal_gap = 4.0  # nominal growth exceeds real by ~4pp (price effect)

    out = []
    for i in range(years):
        # Oil effect on growth (nominal signal)
        oil_term = scen["oil_sensitivity"] * ((oil_price - oil_ref_price) / oil_ref_price) \
                   + 0.05 * ((oil_prod - 1.5) / 1.5)

        # Update GDP growth (nominal): base + scenario drift + oil term + inflation contribution
        nominal_growth_est = gdp_growth + scen["gdp_drift"] + oil_term + max(inflation - core_growth_anchor, 0) * 0.10

        # Keep growth within reasonable band
        nominal_growth_est = max(-5.0, min(nominal_growth_est, 25.0))

        # Update GDP nominal level
        gdp = gdp * (1.0 + nominal_growth_est / 100.0)

        # Inflation mean-reversion towards target plus scenario drift
        inflation_gap = infl_target - inflation
        inflation = inflation + 0.35 * inflation_gap + scen["infl_drift"]

        # Bound inflation
        inflation = max(2.0, min(inflation, 40.0))

        # Approximate real growth: nominal minus inflation and a small wedge
        real_growth = nominal_growth_est - inflation + 1.0  # add 1pp wedge for productivity/improvement
        real_growth = max(-3.0, min(real_growth, 8.0))

        # Unemployment via Okun’s law
        unemployment = unemployment - okun_coeff * (real_growth - core_growth_anchor)
        unemployment = max(4.0, min(unemployment, 25.0))

        # Exchange rate via PPP drift + scenario risk spread
        inflation_diff = max(inflation - (ppp_anchor * 100.0), 0.0) / 100.0
        fx = fx * (1.0 + inflation_diff * 0.35) + scen["fx_spread"]

        # Fiscal balance drift toward base plus scenario shock
        fiscal_balance = fiscal_balance + 0.25 * (fiscal_balance_base - fiscal_balance) + scen["deficit_drift"]
        fiscal_balance = max(-8.0, min(fiscal_balance, 2.0))

        # Update oil assumptions slightly (you can replace with user-defined paths)
        oil_price = oil_price * (1.0 + 0.02 * (1 if scenario == "Optimistic" else (-0.01 if scenario == "Pessimistic" else 0)))
        oil_prod = max(1.2, min(oil_prod + (0.03 if scenario == "Optimistic" else -0.01 if scenario == "Pessimistic" else 0.0), 2.2))

        out.append({
            "Year": year + i + 1,
            "GDP (NGN trn)": round(gdp, 2),
            "Nominal growth (%)": round(nominal_growth_est, 2),
            "Inflation (%)": round(inflation, 2),
            "Real growth (%)": round(real_growth, 2),
            "Unemployment (%)": round(unemployment, 2),
            "FX NGN/USD": round(fx, 2),
            "Oil price (USD/bbl)": round(oil_price, 2),
            "Oil production (mbpd)": round(oil_prod, 2),
            "Fiscal balance (% GDP)": round(fiscal_balance, 2)
        })

    return out

class NigeriaProjectionApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Nigeria 5-Year Economic Projection")
        self.geometry("980x600")
        self.resizable(True, True)

        self._build_ui()

    def _build_ui(self):
        # Inputs frame
        inputs = ttk.LabelFrame(self, text="Assumptions")
        inputs.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

        self.vars = {
            "start_year": tk.IntVar(value=2025),
            "years": tk.IntVar(value=5),
            "gdp_base": tk.DoubleVar(value=100.0),          # NGN trillion (illustrative)
            "gdp_growth_base": tk.DoubleVar(value=14.0),    # %
            "inflation_base": tk.DoubleVar(value=18.0),     # %
            "fx_base": tk.DoubleVar(value=1500.0),          # NGN/USD
            "oil_price_base": tk.DoubleVar(value=80.0),     # USD/bbl
            "oil_prod_base": tk.DoubleVar(value=1.5),       # mbpd
            "fiscal_balance_base": tk.DoubleVar(value=-4.5) # % of GDP
        }

        # Grid inputs
        row = 0
        def add_input(label, var, col=0):
            nonlocal row
            ttk.Label(inputs, text=label).grid(row=row, column=col, sticky="w", padx=8, pady=6)
            ttk.Entry(inputs, textvariable=var, width=12).grid(row=row, column=col+1, sticky="w")
            row += 1

        add_input("Start year", self.vars["start_year"], col=0)
        add_input("Years", self.vars["years"], col=2)
        add_input("Baseline GDP (NGN trillion)", self.vars["gdp_base"], col=0)
        add_input("Baseline nominal GDP growth (%)", self.vars["gdp_growth_base"], col=2)
        add_input("Starting inflation (%)", self.vars["inflation_base"], col=0)
        add_input("Starting FX (NGN/USD)", self.vars["fx_base"], col=2)
        add_input("Oil price (USD/bbl)", self.vars["oil_price_base"], col=0)
        add_input("Oil production (mbpd)", self.vars["oil_prod_base"], col=2)
        add_input("Fiscal balance (% of GDP)", self.vars["fiscal_balance_base"], col=0)

        # Scenario selector
        ttk.Label(inputs, text="Scenario").grid(row=0, column=4, padx=8, pady=6, sticky="w")
        self.scenario_var = tk.StringVar(value="Baseline")
        scen_combo = ttk.Combobox(inputs, textvariable=self.scenario_var, values=["Baseline", "Optimistic", "Pessimistic"], width=12, state="readonly")
        scen_combo.grid(row=0, column=5, sticky="w")

        # Buttons
        btns = ttk.Frame(self)
        btns.pack(fill=tk.X, padx=10)
        ttk.Button(btns, text="Run projection", command=self.run_projection).pack(side=tk.LEFT, padx=5, pady=8)
        ttk.Button(btns, text="Export CSV", command=self.export_csv).pack(side=tk.LEFT, padx=5, pady=8)
        ttk.Button(btns, text="Reset to defaults", command=self.reset_defaults).pack(side=tk.LEFT, padx=5, pady=8)

        # Results table
        columns = ["Year", "GDP (NGN trn)", "Nominal growth (%)", "Inflation (%)",
                   "Real growth (%)", "Unemployment (%)", "FX NGN/USD",
                   "Oil price (USD/bbl)", "Oil production (mbpd)", "Fiscal balance (% GDP)"]
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=18)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Status bar
        self.status = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status, anchor="w").pack(fill=tk.X, padx=10, pady=4)

    def run_projection(self):
        try:
            params = {k: v.get() for k, v in self.vars.items()}
            scenario = self.scenario_var.get()

            results = project_economy(
                start_year=params["start_year"],
                years=params["years"],
                gdp_base=params["gdp_base"],
                gdp_growth_base=params["gdp_growth_base"],
                inflation_base=params["inflation_base"],
                fx_base=params["fx_base"],
                oil_price_base=params["oil_price_base"],
                oil_prod_base=params["oil_prod_base"],
                fiscal_balance_base=params["fiscal_balance_base"],
                scenario=scenario
            )

            # Clear table
            for item in self.tree.get_children():
                self.tree.delete(item)

            # Insert new rows
            for r in results:
                self.tree.insert("", tk.END, values=[r[c] for c in self.tree["columns"]])

            self.status.set(f"Projection complete for scenario: {scenario}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to run projection: {e}")

    def export_csv(self):
        if not self.tree.get_children():
            messagebox.showinfo("No data", "Run a projection first.")
            return

        file = filedialog.asksaveasfilename(
            title="Save CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )
        if not file:
            return

        cols = self.tree["columns"]
        try:
            with open(file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(cols)
                for iid in self.tree.get_children():
                    writer.writerow(self.tree.item(iid)["values"])
            self.status.set(f"Exported to {file}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {e}")

    def reset_defaults(self):
        self.vars["start_year"].set(2025)
        self.vars["years"].set(5)
        self.vars["gdp_base"].set(100.0)
        self.vars["gdp_growth_base"].set(14.0)
        self.vars["inflation_base"].set(18.0)
        self.vars["fx_base"].set(1500.0)
        self.vars["oil_price_base"].set(80.0)
        self.vars["oil_prod_base"].set(1.5)
        self.vars["fiscal_balance_base"].set(-4.5)
        self.scenario_var.set("Baseline")
        self.status.set("Defaults restored")

if __name__ == "__main__":
    app = NigeriaProjectionApp()
    app.mainloop()
