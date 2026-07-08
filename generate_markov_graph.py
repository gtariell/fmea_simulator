"""
generate_markov_graph.py
Генерирует граф состояний марковской модели для статьи.
"""
import matplotlib.pyplot as plt
import networkx as nx

def generate_markov_graph(output_path='markov_graph.png'):
    """Создаёт граф состояний марковской модели."""
    fig, ax = plt.subplots(figsize=(8, 6))
    G = nx.DiGraph()

    G.add_node('S₀', label='S₀\nНорма', pos=(0, 0))
    G.add_node('S₁', label='S₁\nБезопасный\nостанов', pos=(-2, -1.5))
    G.add_node('S₂', label='S₂\nОпасный\nотказ', pos=(2, -1.5))

    G.add_edge('S₀', 'S₁', label='λ_D')
    G.add_edge('S₀', 'S₂', label='λ_DU')
    G.add_edge('S₁', 'S₀', label='μ')
    G.add_edge('S₂', 'S₀', label='μ')

    pos = nx.get_node_attributes(G, 'pos')
    labels = nx.get_node_attributes(G, 'label')
    edge_labels = {(u, v): d['label'] for u, v, d in G.edges(data=True)}

    nx.draw_networkx_nodes(G, pos, node_size=2500, node_color='lightblue',
                          edgecolors='black', linewidths=2, ax=ax)
    nx.draw_networkx_labels(G, pos, labels, font_size=10, ax=ax)
    nx.draw_networkx_edges(G, pos, arrowstyle='->', arrowsize=20,
                          edge_color='black', width=1.5, ax=ax)
    nx.draw_networkx_edge_labels(G, pos, edge_labels, font_size=10, ax=ax)

    ax.set_xlim(-3.5, 3.5)
    ax.set_ylim(-2.5, 1)
    ax.set_title('Граф состояний марковской модели', fontsize=14)
    ax.axis('off')
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return output_path

if __name__ == '__main__':
    generate_markov_graph()