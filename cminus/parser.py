from .grammar import EPSILON, NON_TERMINAL_SET, is_action, build_parse_table
from .parse_tree import TreeNode


def token_to_terminal(token_type, lexeme):
	if token_type == "EOF":
		return "$"
	if token_type == "KEYWORD":
		return lexeme
	if token_type == "ID":
		return "ID"
	if token_type == "NUM":
		return "NUM"
	if token_type == "SYMBOL":
		return lexeme
	return lexeme


class Parser:
	def __init__(self, scanner, codegen):
		self.scanner = scanner
		self.codegen = codegen
		self.parse_table = build_parse_table()
		self.syntax_errors = []
		self.current_token = None
		self.current_terminal = None
		self.in_switch = False
		self._advance()

	def _advance(self):
		token_type, lexeme = self.scanner.get_next_token()
		self.current_token = (token_type, lexeme)
		self.current_terminal = token_to_terminal(token_type, lexeme)

	def _current_line(self):
		return self.scanner.last_token_line

	def _terminal_display(self, terminal):
		return terminal

	def _add_error(self, line, msg):
		self.syntax_errors.append((line, msg))

	def parse(self):
		root = self._parse_nt("Program")
		if root is None:
			root = TreeNode("Program")
		# Add $ as the last child unconditionally
		root.add_child(TreeNode("$"))
		return root

	def _parse_nt(self, nt):
		node = TreeNode(nt)

		# Context-sensitive switch tracking
		old_in_switch = self.in_switch
		if nt == "SwitchStmt":
			self.in_switch = True

		try:
			while True:
				terminal = self.current_terminal

				# Context-sensitive FOLLOW sets: outside switch, case and default are always illegal
				if terminal in self.parse_table[nt] and not (not self.in_switch and terminal in {"case", "default"}):
					entry = self.parse_table[nt][terminal]

					if entry == "synch":
						# Pop NT from stack (synch: pop the non-terminal)
						line = self._current_line()
						self._add_error(line, f"missing {nt}")
						return None  # Node is discarded

					for sym in entry:
						if is_action(sym):
							self.codegen.code_gen(sym)
						elif sym == EPSILON:
							node.add_child(TreeNode("epsilon"))
						elif sym in NON_TERMINAL_SET:
							child = self._parse_nt(sym)
							if child is not None:
								node.add_child(child)
						else:
							# Terminal
							if self.current_terminal == sym:
								# Match
								tok_type, tok_lex = self.current_token
								self.codegen.last_lexeme = tok_lex
								self.codegen.last_line = self._current_line()
								if tok_type == "EOF":
									node.add_child(TreeNode("$"))
								else:
									node.add_child(TreeNode(f"({tok_type}, {tok_lex}) "))
								self._advance()
							elif self.current_terminal == "$":
								# EOF reached, missing terminal
								line = self._current_line()
								self._add_error(line, f"missing {self._terminal_display(sym)}")
							else:
								# Terminal mismatch: insert the missing terminal (pop from stack)
								line = self._current_line()
								self._add_error(line, f"missing {self._terminal_display(sym)}")
					return node
				else:
					# No entry in parse table (and not synch):
					# Skip the current input token (illegal token)
					if terminal == "$":
						# EOF reached while expecting something
						line = self._current_line()
						self._add_error(line, f"missing {nt}")
						return None

					line = self._current_line()
					tok_type, tok_lex = self.current_token
					if tok_type == "KEYWORD":
						display = tok_lex
					elif tok_type == "ID":
						display = "ID"
					elif tok_type == "NUM":
						display = "NUM"
					elif tok_type == "SYMBOL":
						display = tok_lex
					else:
						display = tok_lex
					self._add_error(line, f"illegal {display}")
					self._advance()
					# Continue the loop to try again with the new token
		finally:
			self.in_switch = old_in_switch
