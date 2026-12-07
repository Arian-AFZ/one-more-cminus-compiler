from .semantic import Item, SemanticChecks
from .symbol_table import SymbolTable


OPCODES = {"+": "ADD", "-": "SUB", "*": "MULT", "/": "DIV", "<": "LT", "==": "EQ"}


class CodeGen(SymbolTable, SemanticChecks):
	"""Semantic analyser and three address code generator.

	Memory map (all addresses are multiples of four):
		100  SP       runtime stack pointer (grows upwards)
		104  PTR      cursor used by the frame save/restore loops
		108  TMP      scratch cell for the loop conditions
		112  RA       return address of the function that is returning
		116  RETVAL   return value of the function that is returning
		120  ARGS     area used to hand the actual parameters to the callee
		248  ARG_RA   area used to hand the return address to the callee
		500  DATA     global variables, then one contiguous frame per function
	"""

	SP = 100
	PTR = 104
	TMP = 108
	RA = 112
	RETVAL = 116
	ARG_BASE = 120
	ARG_RA = 248
	DATA_BASE = 500
	WORD = 4

	def __init__(self):
		self.pb = []
		self.ss = []
		self.op_stack = []
		self.ctrl = []
		self.call_stack = []
		self.switch_stack = []
		self.break_stack = []
		self.next_addr = self.DATA_BASE
		self.scopes = [{}]
		self.cur_func = None
		self.semantic_errors = []
		self.error_lines = set()
		self.pending_type = "int"
		self.pending_name = None
		self.pending_line = 0
		self.stmt_name = None
		self.stmt_line = 0
		self.last_decl = None
		self.last_lexeme = ""
		self.last_line = 1
		self.scopes[0]["output"] = {"kind": "func", "name": "output", "ret_type": "void",
									"params": [{"type": "int", "addr": 0}], "entry": 0,
									"builtin": True}
		self._emit_startup()

	# -- low level helpers ------------------------------------------------

	def emit(self, op, a1="", a2="", a3=""):
		self.pb.append([op, str(a1), str(a2), str(a3)])
		return len(self.pb) - 1

	def hole(self):
		self.pb.append(None)
		return len(self.pb) - 1

	def fill(self, index, op, a1="", a2="", a3=""):
		self.pb[index] = [op, str(a1), str(a2), str(a3)]

	def here(self):
		return len(self.pb)

	def alloc(self, count=1):
		address = self.next_addr
		self.next_addr += self.WORD * count
		return address

	def temp(self):
		return str(self.alloc())

	def pop_item(self):
		if self.ss:
			return self.ss.pop()
		return Item("#0", "int")

	# -- program prologue / epilogue --------------------------------------

	def _emit_startup(self):
		"""Zero the data area, then set the runtime stack pointer."""
		self.emit("ASSIGN", "#%d" % self.ARG_BASE, self.PTR)
		self.zero_bound = self.emit("LT", self.PTR, "#0", self.TMP)
		self.emit("JPF", self.TMP, 6)
		self.emit("ASSIGN", "#0", "@%d" % self.PTR)
		self.emit("ADD", self.PTR, "#%d" % self.WORD, self.PTR)
		self.emit("JP", 1)
		self.emit("ASSIGN", "#0", self.RETVAL)
		self.stack_init = self.emit("ASSIGN", "#0", self.SP)

	def finalize(self):
		"""Call main and patch the addresses that only the end of the input reveals."""
		main = self.scopes[0].get("main")
		if main is not None and main["kind"] == "func" and not main.get("builtin"):
			self.emit("ASSIGN", "#%d" % (self.here() + 2), self.ARG_RA)
			self.emit("JP", main["entry"])
		data_end = self.next_addr
		self.pb[self.zero_bound][2] = "#%d" % data_end
		self.pb[self.stack_init][1] = "#%d" % (data_end + self.WORD)

	def render(self):
		lines = []
		for index, quad in enumerate(self.pb):
			if quad is None:
				# An unfilled hole can only survive in a program that is not
				# emitted anyway; keep the listing well formed.
				quad = ["ASSIGN", "#0", str(self.RETVAL), ""]
			lines.append("%d\t(%s, %s, %s, %s)" % (index, quad[0], quad[1], quad[2], quad[3]))
		return lines

	# -- action symbol dispatch -------------------------------------------

	def code_gen(self, action):
		handler = getattr(self, "act_" + action[1:], None)
		if handler is None:
			return
		try:
			handler()
		except Exception:
			# A program that already failed a semantic check may drive the
			# routines into an inconsistent state; keep collecting errors.
			if not self.semantic_errors:
				raise

	# -- declarations ------------------------------------------------------

	def act_ptype(self):
		self.pending_type = self.last_lexeme

	def act_decl_id(self):
		self.pending_name = self.last_lexeme
		self.pending_line = self.last_line

	def act_var_decl(self):
		name = self.pending_name
		if self.pending_type == "void":
			self.error(self.pending_line, "Illegal type of void for '%s'." % name)
		sym = {"kind": "var", "name": name, "type": "int", "addr": self.alloc()}
		self.scopes[-1][name] = sym
		self.last_decl = sym

	def act_array_decl(self):
		size_item = self.pop_item()
		name = self.pending_name
		if self.pending_type == "void":
			self.error(self.pending_line, "Illegal type of void for '%s'." % name)
		try:
			size = int(size_item.addr.lstrip("#"))
		except ValueError:
			size = 1
		if size < 1:
			size = 1
		sym = {"kind": "array", "name": name, "type": "array", "addr": self.alloc(size), "size": size}
		self.scopes[-1][name] = sym
		self.last_decl = sym

	def act_push_decl_var(self):
		sym = self.last_decl
		if sym is None:
			self.ss.append(Item("#0", "int"))
		else:
			self.ss.append(Item("%d" % sym["addr"], "int", sym))

	def act_param_scalar(self):
		name = self.pending_name
		if self.pending_type == "void":
			self.error(self.pending_line, "Illegal type of void for '%s'." % name)
		sym = {"kind": "var", "name": name, "type": "int", "addr": self.alloc()}
		self.scopes[-1][name] = sym
		if self.cur_func is not None:
			self.cur_func["sym"]["params"].append({"type": "int", "addr": sym["addr"]})

	def act_param_array(self):
		name = self.pending_name
		sym = {"kind": "param_array", "name": name, "type": "array", "addr": self.alloc()}
		self.scopes[-1][name] = sym
		if self.cur_func is not None:
			self.cur_func["sym"]["params"].append({"type": "array", "addr": sym["addr"]})

	# -- functions ---------------------------------------------------------

	def act_func_begin(self):
		name = self.pending_name
		sym = {"kind": "func", "name": name, "ret_type": self.pending_type,
			   "params": [], "entry": 0}
		self.scopes[0][name] = sym
		self.scopes.append({})
		skip = self.hole()
		sym["entry"] = self.here()
		frame_start = self.next_addr
		self.cur_func = {"sym": sym, "skip": skip, "frame_start": frame_start,
						 "ret_cell": self.alloc(), "returns": [], "labels": {},
						 "gotos": [], "frame_bound": None}
		self.break_stack = []

	def act_func_prologue(self):
		func = self.cur_func
		if func is None:
			return
		# Push the whole frame of this function on the runtime stack so that
		# recursive activations do not overwrite the caller's cells.
		self.emit("ASSIGN", "#%d" % func["frame_start"], self.PTR)
		bound = self.emit("LT", self.PTR, "#0", self.TMP)
		jpf = self.emit("JPF", self.TMP, 0)
		self.emit("ASSIGN", "@%d" % self.PTR, "@%d" % self.SP)
		self.emit("ADD", self.SP, "#%d" % self.WORD, self.SP)
		self.emit("ADD", self.PTR, "#%d" % self.WORD, self.PTR)
		self.emit("JP", bound)
		self.pb[jpf][2] = str(self.here())
		func["frame_bound"] = bound
		# Copy the actual parameters and the return address into the frame.
		for index, param in enumerate(func["sym"]["params"]):
			self.emit("ASSIGN", self.ARG_BASE + self.WORD * index, param["addr"])
		self.emit("ASSIGN", self.ARG_RA, func["ret_cell"])

	def act_func_end(self):
		func = self.cur_func
		if func is None:
			return
		epilogue = self.here()
		for index in func["returns"]:
			self.fill(index, "JP", epilogue)
		for _name, index in func["gotos"]:
			self.fill(index, "JP", epilogue)
		self.emit("ASSIGN", func["ret_cell"], self.RA)
		frame_end = self.next_addr
		if func["frame_bound"] is not None:
			self.pb[func["frame_bound"]][2] = "#%d" % frame_end
		self.emit("ASSIGN", "#%d" % frame_end, self.PTR)
		bound = self.emit("LT", "#%d" % func["frame_start"], self.PTR, self.TMP)
		jpf = self.emit("JPF", self.TMP, 0)
		self.emit("SUB", self.PTR, "#%d" % self.WORD, self.PTR)
		self.emit("SUB", self.SP, "#%d" % self.WORD, self.SP)
		self.emit("ASSIGN", "@%d" % self.SP, "@%d" % self.PTR)
		self.emit("JP", bound)
		self.pb[jpf][2] = str(self.here())
		self.emit("JP", "@%d" % self.RA)
		self.fill(func["skip"], "JP", self.here())
		self.scopes.pop()
		self.cur_func = None
		self.break_stack = []

	def act_return_void(self):
		if self.cur_func is None:
			return
		self.cur_func["returns"].append(self.hole())

	def act_return_value(self):
		value = self.pop_item()
		self.emit("ASSIGN", value.addr, self.RETVAL)
		if self.cur_func is None:
			return
		self.cur_func["returns"].append(self.hole())

	# -- expressions -------------------------------------------------------

	def act_pnum(self):
		self.ss.append(Item("#" + self.last_lexeme, "int"))

	def act_pid(self):
		self.resolve(self.last_lexeme, self.last_line)

	def act_stmt_id(self):
		self.stmt_name = self.last_lexeme
		self.stmt_line = self.last_line

	def act_pid_pending(self):
		self.resolve(self.stmt_name, self.stmt_line)

	def act_pop(self):
		self.pop_item()

	def act_push_op(self):
		self.op_stack.append(self.last_lexeme)

	def act_do_op(self):
		op = self.op_stack.pop() if self.op_stack else "+"
		right = self.pop_item()
		left = self.pop_item()
		line = self.last_line
		if self.need_int(left, line):
			self.need_int(right, line)
		result = self.temp()
		self.emit(OPCODES.get(op, "ADD"), left.addr, right.addr, result)
		self.ss.append(Item(result, "int"))

	def act_unary_minus(self):
		operand = self.pop_item()
		self.need_int(operand, self.last_line)
		result = self.temp()
		self.emit("SUB", "#0", operand.addr, result)
		self.ss.append(Item(result, "int"))

	def act_unary_plus(self):
		operand = self.pop_item()
		self.need_int(operand, self.last_line)
		self.ss.append(Item(operand.addr, "int", operand.sym))

	def act_assign(self):
		rhs = self.pop_item()
		lhs = self.ss[-1] if self.ss else Item("#0", "int")
		if lhs.type != rhs.type:
			self.error(self.last_line, "Type mismatch in operands, Got %s instead of %s." % (lhs.type, rhs.type))
		self.emit("ASSIGN", rhs.addr, lhs.addr)

	def act_array_index(self):
		index = self.pop_item()
		base = self.pop_item()
		line = self.last_line
		if base.type != "array":
			self.error(line, "Type mismatch in operands, Got %s instead of array." % base.type)
		elif index.type != "int":
			self.error(line, "Type mismatch in operands, Got %s instead of int." % index.type)
		offset = self.temp()
		self.emit("MULT", index.addr, "#%d" % self.WORD, offset)
		address = self.temp()
		self.emit("ADD", base.addr, offset, address)
		self.ss.append(Item("@" + address, "int"))

	# -- function calls ----------------------------------------------------

	def act_call_begin(self):
		self.call_stack.append((len(self.ss), self.last_line))

	def act_call_end(self):
		base_len, line = self.call_stack.pop()
		args = self.ss[base_len:]
		sym = self.ss[base_len - 1].sym if base_len >= 1 else None
		del self.ss[max(base_len - 1, 0):]
		if sym is None or sym.get("kind") != "func":
			self.ss.append(Item("#0", "int"))
			return
		params = sym["params"]
		if sym.get("builtin"):
			if len(args) != 1:
				self.error(line, "Mismatch in numbers of arguments of '%s'." % sym["name"])
			else:
				if args[0].type != "int":
					self.error(line, "Mismatch in type of argument 1 of '%s'. Expected 'int' but got '%s' instead."
							   % (sym["name"], args[0].type))
				self.emit("PRINT", args[0].addr)
			self.ss.append(Item("#0", "void"))
			return
		if len(args) != len(params):
			self.error(line, "Mismatch in numbers of arguments of '%s'." % sym["name"])
		else:
			for index in range(len(args)):
				if args[index].type != params[index]["type"]:
					self.error(line, "Mismatch in type of argument %d of '%s'. Expected '%s' but got '%s' instead."
							   % (index + 1, sym["name"], params[index]["type"], args[index].type))
					break
		for index, arg in enumerate(args[:len(params)]):
			self.emit("ASSIGN", arg.addr, self.ARG_BASE + self.WORD * index)
		self.emit("ASSIGN", "#%d" % (self.here() + 2), self.ARG_RA)
		self.emit("JP", sym["entry"])
		if sym["ret_type"] == "void":
			self.ss.append(Item("#0", "void"))
		else:
			result = self.temp()
			self.emit("ASSIGN", self.RETVAL, result)
			self.ss.append(Item(result, "int"))

	# -- control flow ------------------------------------------------------

	def act_save_if(self):
		condition = self.pop_item()
		self.ctrl.append(["if", condition, self.hole()])

	def act_if_end(self):
		_kind, condition, hole = self.ctrl.pop()
		self.fill(hole, "JPF", condition.addr, self.here())

	def act_else_begin(self):
		_kind, condition, hole = self.ctrl.pop()
		skip = self.hole()
		self.fill(hole, "JPF", condition.addr, self.here())
		self.ctrl.append(["else", skip])

	def act_else_end(self):
		_kind, skip = self.ctrl.pop()
		self.fill(skip, "JP", self.here())

	def act_while_label(self):
		self.ctrl.append(["while", self.here(), None, None])
		self.break_stack.append([])

	def act_save_while(self):
		frame = self.ctrl[-1]
		frame[2] = self.pop_item()
		frame[3] = self.hole()

	def act_while_end(self):
		_kind, start, condition, hole = self.ctrl.pop()
		self.emit("JP", start)
		end = self.here()
		self.fill(hole, "JPF", condition.addr, end)
		for index in self.break_stack.pop():
			self.fill(index, "JP", end)

	def act_break(self):
		if not self.break_stack:
			self.error(self.last_line, "No 'while' found for 'break'.")
			return
		self.break_stack[-1].append(self.hole())

	def act_label_def(self):
		if self.cur_func is None:
			return
		name = self.stmt_name
		target = self.here()
		self.cur_func["labels"][name] = target
		remaining = []
		for pending_name, index in self.cur_func["gotos"]:
			if pending_name == name:
				self.fill(index, "JP", target)
			else:
				remaining.append((pending_name, index))
		self.cur_func["gotos"] = remaining

	def act_goto(self):
		if self.cur_func is None:
			return
		name = self.last_lexeme
		if name in self.cur_func["labels"]:
			self.emit("JP", self.cur_func["labels"][name])
		else:
			self.cur_func["gotos"].append((name, self.hole()))

	# -- switch ------------------------------------------------------------

	def act_switch_begin(self):
		value = self.pop_item()
		holder = self.temp()
		self.emit("ASSIGN", value.addr, holder)
		self.switch_stack.append({"value": holder, "cases": [], "default": None,
								  "dispatch": self.hole()})
		self.break_stack.append([])

	def act_case_label(self):
		constant = self.pop_item()
		if self.switch_stack:
			self.switch_stack[-1]["cases"].append((constant.addr, self.here()))

	def act_default_label(self):
		if self.switch_stack:
			self.switch_stack[-1]["default"] = self.here()

	def act_switch_end(self):
		switch = self.switch_stack.pop()
		# The case bodies are laid out one after another so that a case without
		# a break falls through to the next one; the tests are emitted here.
		after_bodies = self.hole()
		self.fill(switch["dispatch"], "JP", self.here())
		for constant, target in switch["cases"]:
			result = self.temp()
			self.emit("EQ", switch["value"], constant, result)
			index = self.here()
			self.emit("JPF", result, index + 2)
			self.emit("JP", target)
		if switch["default"] is not None:
			self.emit("JP", switch["default"])
		end = self.here()
		self.fill(after_bodies, "JP", end)
		for index in self.break_stack.pop():
			self.fill(index, "JP", end)
