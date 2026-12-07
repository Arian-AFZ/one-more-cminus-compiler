from .scanner import Scanner
from .codegen import CodeGen
from .parser import Parser
from .parse_tree import format_tree


def main():
	with open("input.txt", "r", encoding="utf-8") as input_file:
		text = input_file.read()

	scanner = Scanner(text)
	codegen = CodeGen()
	parser = Parser(scanner, codegen)
	root = parser.parse()
	codegen.finalize()

	# Write parse tree
	lines = format_tree(root)
	with open("parse_tree.txt", "w", encoding="utf-8") as f:
		for line in lines:
			f.write(line + "\n")

	# Write syntax errors
	with open("syntax_errors.txt", "w", encoding="utf-8") as f:
		if not parser.syntax_errors:
			f.write("There is no syntax error.\n")
		else:
			for line_no, msg in parser.syntax_errors:
				f.write(f"#{line_no} : syntax error, {msg}\n")

	# Write semantic errors
	with open("semantic_errors.txt", "w", encoding="utf-8") as f:
		if not codegen.semantic_errors:
			f.write("The input program is semantically correct.\n")
		else:
			for line_no, msg in sorted(codegen.semantic_errors, key=lambda item: item[0]):
				f.write(f"#{line_no} : Semantic Error! {msg}\n")

	# Write the three address codes
	with open("output.txt", "w", encoding="utf-8") as f:
		if codegen.semantic_errors or parser.syntax_errors:
			f.write("The output code has not been generated.\n")
		else:
			for line in codegen.render():
				f.write(line + "\n")
