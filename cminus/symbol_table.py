from .semantic import Item


class SymbolTable:
	def lookup(self, name):
		for scope in reversed(self.scopes):
			if name in scope:
				return scope[name]
		return None

	def item_of(self, sym):
		kind = sym["kind"]
		if kind == "func":
			return Item("#0", "func", sym)
		if kind == "array":
			# A declared array evaluates to the immediate value of its base address.
			return Item("#%d" % sym["addr"], "array", sym)
		if kind == "param_array":
			# An array parameter is a cell holding the base address of the array.
			return Item("%d" % sym["addr"], "array", sym)
		return Item("%d" % sym["addr"], "int", sym)

	def resolve(self, name, line):
		sym = self.lookup(name)
		if sym is None:
			self.error(line, "'%s' is not defined." % name)
			self.ss.append(Item("#0", "int"))
			return
		self.ss.append(self.item_of(sym))
