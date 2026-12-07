class Item:
	__slots__ = ("addr", "type", "sym")

	def __init__(self, addr, type_="int", sym=None):
		self.addr = str(addr)
		self.type = type_
		self.sym = sym


class SemanticChecks:
	def error(self, line, message):
		# Every statement is assumed to contain at most one semantic error.
		if line in self.error_lines:
			return
		self.error_lines.add(line)
		self.semantic_errors.append((line, message))

	def need_int(self, item, line):
		if item.type != "int":
			self.error(line, "Type mismatch in operands, Got %s instead of int." % item.type)
			return False
		return True
