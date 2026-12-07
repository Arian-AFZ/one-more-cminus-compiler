KEYWORDS = ["break", "else", "for", "if", "int", "return", "void", "goto", "switch", "case", "default", "while"]

KEYWORD_SET = set(KEYWORDS)

WHITESPACE_CHARS = {" ", "\n", "\r", "\t", "\v", "\f"}

SYMBOL_CHARS = {";", ":", ",", "[", "]", "(", ")", "{", "}", "+", "-", "*", "/", "=", "<"}


def is_letter(ch):
	return ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def is_digit(ch):
	return "0" <= ch <= "9"


def is_id_char(ch):
	return is_letter(ch) or is_digit(ch)


def is_whitespace(ch):
	return ch in WHITESPACE_CHARS


def is_symbol_char(ch):
	return ch in SYMBOL_CHARS


def is_delimiter(ch):
	return ch == "" or is_whitespace(ch) or is_symbol_char(ch)
