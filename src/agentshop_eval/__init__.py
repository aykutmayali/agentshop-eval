"""AgentShop Eval: compare a Shopify store's agent-facing answers to merchant ground truth.

The package is organized so each layer can be replaced without rewriting the
others: adapters talk to a store surface, checks compare observations to
ground truth, and reporters turn findings into HTML and Markdown.
"""

from agentshop_eval.models import Finding, Report, Scorecard

__all__ = ["Finding", "Report", "Scorecard", "__version__"]

__version__ = "0.1.0"
