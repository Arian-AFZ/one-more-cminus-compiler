from .tokens import (
	KEYWORDS, KEYWORD_SET, is_letter, is_digit, is_id_char,
	is_whitespace, is_symbol_char, is_delimiter,
)


class Scanner:
	def __init__(self, text):
		self.text = text
		self.index = 0
		self.line = 1
		self.last_token_line = 1
		self.errors = []
		self.symbol_table = []
		self._symbol_set = set()
		self._init_symbol_table()

	def _init_symbol_table(self):
		for keyword in KEYWORDS:
			self._add_symbol(keyword)

	def _add_symbol(self, lexeme):
		if lexeme not in self._symbol_set:
			self._symbol_set.add(lexeme)
			self.symbol_table.append(lexeme)

	def _peek(self):
		if self.index < len(self.text):
			return self.text[self.index]
		return ""

	def _peek_next(self):
		if self.index + 1 < len(self.text):
			return self.text[self.index + 1]
		return ""

	def _advance(self):
		ch = self.text[self.index]
		self.index += 1
		return ch

	def _add_error(self, line, lexeme, message):
		self.errors.append((line, lexeme, message))

	def _consume_whitespace(self):
		while self.index < len(self.text) and is_whitespace(self.text[self.index]):
			if self.text[self.index] == "\n":
				self.line += 1
			self.index += 1

	def _scan_identifier(self):
		start_line = self.line
		start = self.index

		while self.index < len(self.text) and is_id_char(self.text[self.index]):
			self.index += 1

		if self.index >= len(self.text) or is_delimiter(self.text[self.index]):
			lexeme = self.text[start:self.index]
			token_type = "KEYWORD" if lexeme in KEYWORD_SET else "ID"
			if token_type == "ID":
				self._add_symbol(lexeme)
			return token_type, lexeme, start_line

		# Invalid input inside an identifier: consume only the prefix and the invalid character.
		self.index += 1
		lexeme = self.text[start:self.index]
		self._add_error(start_line, lexeme, "Invalid input")
		return None

	def _scan_number(self):
		start_line = self.line
		start = self.index

		while self.index < len(self.text) and is_digit(self.text[self.index]):
			self.index += 1

		digits_end = self.index
		leading_zero = self.text[start] == "0" and (digits_end - start) > 1

		if leading_zero:
			while self.index < len(self.text) and is_id_char(self.text[self.index]):
				self.index += 1
			lexeme = self.text[start:self.index]
			self._add_error(start_line, lexeme, "Invalid number")
			return None

		if self.index < len(self.text) and is_id_char(self.text[self.index]):
			while self.index < len(self.text) and is_id_char(self.text[self.index]):
				self.index += 1
			lexeme = self.text[start:self.index]
			self._add_error(start_line, lexeme, "Invalid number")
			return None

		lexeme = self.text[start:digits_end]
		return "NUM", lexeme, start_line

	def _scan_slash(self):
		start_line = self.line
		next_char = self._peek_next()

		if next_char == "*":
			comment_start = self.index
			self.index += 2
			while self.index < len(self.text):
				if self.text[self.index] == "\n":
					self.line += 1
					self.index += 1
					continue
				if self.text[self.index] == "*" and self._peek_next() == "/":
					self.index += 2
					return None
				self.index += 1

			# EOF reached with an unclosed comment.
			lexeme = self.text[comment_start:]
			if len(lexeme) > 9:
				lexeme = lexeme[:9] + "..."
			self._add_error(start_line, lexeme, "Unclosed comment")
			return None

		self.index += 1
		return "SYMBOL", "/", start_line

	def _scan_symbol(self):
		start_line = self.line
		ch = self.text[self.index]

		if ch == "=":
			if self._peek_next() == "=":
				self.index += 2
				return "SYMBOL", "==", start_line
			self.index += 1
			return "SYMBOL", "=", start_line

		if ch == "*":
			if self._peek_next() == "/":
				self._add_error(start_line, "*/", "Unmatched comment")
				self.index += 2
				return None
			self.index += 1
			return "SYMBOL", "*", start_line

		self.index += 1
		return "SYMBOL", ch, start_line

	def get_next_token(self):
		while True:
			if self.index >= len(self.text):
				self.last_token_line = self.line + 1
				return "EOF", "$"

			ch = self._peek()

			if is_whitespace(ch):
				self._consume_whitespace()
				continue

			if is_letter(ch):
				token = self._scan_identifier()
				if token is None:
					continue
				token_type, lexeme, line = token
				self.last_token_line = line
				return token_type, lexeme

			if is_digit(ch):
				token = self._scan_number()
				if token is None:
					continue
				token_type, lexeme, line = token
				self.last_token_line = line
				return token_type, lexeme

			if ch == "/":
				token = self._scan_slash()
				if token is None:
					continue
				token_type, lexeme, line = token
				self.last_token_line = line
				return token_type, lexeme

			if is_symbol_char(ch):
				token = self._scan_symbol()
				if token is None:
					continue
				token_type, lexeme, line = token
				self.last_token_line = line
				return token_type, lexeme

			# Invalid input: a character that cannot start any token.
			self._add_error(self.line, ch, "Invalid input")
			self.index += 1
