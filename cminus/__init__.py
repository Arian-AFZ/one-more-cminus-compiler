"""One-pass compiler for C-minus.

Pipeline: Scanner -> Parser (LL(1), predictive recursive descent) -> CodeGen
(semantic checks + three-address code), driven by cminus.driver.main().
"""
