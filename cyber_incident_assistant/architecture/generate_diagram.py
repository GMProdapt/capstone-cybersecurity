"""Generate high-level architecture diagram for the Cyber Incident Response Assistant."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def create_architecture_diagram():
    fig, ax = plt.subplots(1, 1, figsize=(20, 12))
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 12)
    ax.axis('off')
    ax.set_facecolor('#1a1a2e')
    fig.patch.set_facecolor('#1a1a2e')

    colors = {
        'data': '#e94560',
        'rag': '#16213e',
        'agents': '#533483',
        'api': '#e07c24',
        'ui': '#2ecc71',
        'feedback': '#00b4d8'
    }

    def draw_box(ax, x, y, w, h, color, label, sublabel='', alpha=0.9):
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                              facecolor=color, edgecolor='white', linewidth=2, alpha=alpha)
        ax.add_patch(box)
        ax.text(x + w/2, y + h/2 + 0.1, label, ha='center', va='center',
                fontsize=10, fontweight='bold', color='white')
        if sublabel:
            ax.text(x + w/2, y + h/2 - 0.35, sublabel, ha='center', va='center',
                    fontsize=7.5, color='white', alpha=0.8)

    def draw_arrow(ax, x1, y1, x2, y2, color='#ffffff', label=''):
        arrow = FancyArrowPatch((x1, y1), (x2, y2),
                                 arrowstyle='->', color=color, linewidth=2,
                                 connectionstyle='arc3,rad=0')
        ax.add_patch(arrow)
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + 0.2
            ax.text(mx, my, label, ha='center', va='bottom',
                    fontsize=7, color=color, style='italic')

    ax.text(10, 11.5, 'AI-Powered Cybersecurity Incident Response Assistant',
            ha='center', va='center', fontsize=18, fontweight='bold', color='#f5c518')

    # Layer 1: Data Layer
    draw_box(ax, 0.5, 9.5, 3, 1.2, colors['data'], '[1] Data Ingestion', 'CSV / Kaggle / API')
    draw_box(ax, 4, 9.5, 3, 1.2, colors['data'], '[2] Preprocessing', 'Clean -> Chunk -> Embed')
    draw_box(ax, 7.5, 9.5, 2.5, 1.2, colors['data'], '[3] Sample Data', '20 Incidents')
    draw_box(ax, 10.5, 9.5, 2.5, 1.2, colors['data'], '[4] Feedback Store', 'SQLite DB')
    draw_box(ax, 13.5, 9.5, 2.5, 1.2, colors['data'], '[5] Vector Store', 'FAISS Index')
    draw_box(ax, 16.5, 9.5, 2.5, 1.2, colors['data'], '[6] Keyword Index', 'Whoosh Index')

    # Layer 2: RAG Pipeline
    draw_box(ax, 1, 7.5, 3, 1.2, colors['rag'], '[7] Hybrid Search', 'Semantic + Keyword')
    draw_box(ax, 4.5, 7.5, 2.5, 1.2, colors['rag'], '[8] Semantic Search', 'FAISS IP Search')
    draw_box(ax, 7.5, 7.5, 2.5, 1.2, colors['rag'], '[9] Keyword Search', 'Whoosh BM25F')
    draw_box(ax, 10.5, 7.5, 3, 1.2, colors['rag'], '[10] Metadata Filtering', 'Severity / Asset / Type')
    draw_box(ax, 14, 7.5, 3, 1.2, colors['rag'], '[11] Re-ranking', 'Score Fusion')

    # Layer 3: Agents
    draw_box(ax, 0.5, 5.2, 3, 1.2, colors['agents'], '[12] Threat Classification', 'Attack Type + Severity')
    draw_box(ax, 4, 5.2, 3, 1.2, colors['agents'], '[13] Mitigation Recommender', 'Past Incidents -> Actions')
    draw_box(ax, 7.5, 5.2, 2.5, 1.2, colors['agents'], '[14] Incident Router', 'Team Assignment + SLA')
    draw_box(ax, 10.5, 5.2, 2.5, 1.2, colors['agents'], '[15] Threat Predictor', 'Random Forest Model')
    draw_box(ax, 13.5, 5.2, 2.5, 1.2, colors['agents'], '[16] LLM-as-Judge', 'Quality Evaluation')
    draw_box(ax, 16.5, 5.2, 2.5, 1.2, colors['agents'], '[17] Feedback Learner', 'Continuous Improvement')

    # Layer 4: Orchestrator
    draw_box(ax, 3, 3.3, 5, 1.3, '#e07c24', '[18] Multi-Agent Orchestrator', 'Workflow Coordination')
    draw_box(ax, 9, 3.3, 4, 1.3, '#e07c24', '[19] XAI Explanation Engine', 'SHAP-style Interpretability')
    draw_box(ax, 14, 3.3, 3.5, 1.3, '#e07c24', '[20] Continuous Learning Loop', 'Feedback -> Improvement')

    # Layer 5: API Layer
    draw_box(ax, 2, 1.3, 4, 1.2, colors['api'], '[21] FastAPI Backend', 'REST API Endpoints')
    draw_box(ax, 7, 1.3, 3, 1.2, colors['api'], '[22] Input Validation', 'Pydantic Guardrails')
    draw_box(ax, 11, 1.3, 3, 1.2, colors['api'], '[23] CORS + Security', 'Middleware')

    # Layer 6: UI
    draw_box(ax, 5, 0.1, 4, 1, colors['ui'], '[24] Streamlit Frontend', 'Analyst Dashboard')
    draw_box(ax, 10.5, 0.1, 4, 1, colors['ui'], '[25] Reports & Visualization', 'Metrics & Logs')

    # Arrows
    draw_arrow(ax, 2, 9.5, 2, 8.7, '#e94560', 'Embeddings')
    draw_arrow(ax, 5.5, 9.5, 5.5, 8.7, '#e94560', 'Cleaned Data')
    draw_arrow(ax, 2, 7.5, 2, 6.4, '#16213e', 'Ranked Results')
    draw_arrow(ax, 12, 7.5, 12, 6.4, '#16213e', 'Filtered Results')
    for x in [2, 5.5, 9, 11.5, 14.5]:
        draw_arrow(ax, x, 5.2, x, 4.6, '#533483')
    draw_arrow(ax, 3, 5.2, 5.5, 4.6, '#533483')
    draw_arrow(ax, 12, 5.2, 11, 4.6, '#533483')
    draw_arrow(ax, 5.5, 3.3, 4, 2.5, '#e07c24', 'Structured Response')
    draw_arrow(ax, 4, 1.3, 7, 1.1, '#e07c24', 'JSON Response')
    draw_arrow(ax, 10, 1.3, 12, 1.1, '#e07c24')
    draw_arrow(ax, 14, 0.1, 14, 0.6, '#00b4d8', 'Feedback')
    draw_arrow(ax, 14, 1.3, 14, 2.0, '#00b4d8')
    draw_arrow(ax, 14, 3.3, 14, 4.0, '#00b4d8')

    legend_elements = [
        mpatches.Patch(facecolor=colors['data'], edgecolor='white', label='Data Layer'),
        mpatches.Patch(facecolor=colors['rag'], edgecolor='white', label='RAG Pipeline'),
        mpatches.Patch(facecolor=colors['agents'], edgecolor='white', label='AI Agents'),
        mpatches.Patch(facecolor=colors['api'], edgecolor='white', label='API Layer'),
        mpatches.Patch(facecolor=colors['ui'], edgecolor='white', label='Frontend UI'),
        mpatches.Patch(facecolor=colors['feedback'], edgecolor='white', label='Feedback Loop'),
    ]
    ax.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, -0.02),
              ncol=6, framealpha=0.8, fontsize=9)

    filepath = os.path.join(OUTPUT_DIR, 'architecture_diagram.png')
    plt.tight_layout()
    plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close()
    print(f"Architecture diagram saved to: {filepath}")


if __name__ == "__main__":
    create_architecture_diagram()
