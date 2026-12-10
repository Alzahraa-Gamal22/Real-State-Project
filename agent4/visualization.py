import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def save_scenario_chart(scenarios, output_path="scenario_comparison.png"):
    names=[x["name"] for x in scenarios]
    noi=[x["noi_egp"] for x in scenarios]
    cash=[x["annual_cash_flow_after_debt_egp"] for x in scenarios]
    fig, ax=plt.subplots(figsize=(9,5))
    x=range(len(names))
    width=0.36
    ax.bar([i-width/2 for i in x], noi, width, label="NOI (EGP)")
    ax.bar([i+width/2 for i in x], cash, width, label="Cash Flow After Debt (EGP)")
    ax.set_xticks(list(x), names)
    ax.set_ylabel("EGP / year")
    ax.set_title("Agent 4 - Scenario Analysis")
    ax.axhline(0, linewidth=0.8)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path,dpi=160)
    plt.close(fig)
    return output_path
