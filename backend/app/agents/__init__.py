"""The reasoning steps of the workflow.

Each module works on plain claim records, so it can be tested without a database or a
language model. Rules always run first. The model can add to them but never replace them.
"""
