# Terminal representation for the parser:
# Keywords: "int", "void", "if", "else", "while", "break", "return", "goto", "switch", "case", "default"
# Symbols: ";", ":", ",", "[", "]", "(", ")", "{", "}", "+", "-", "*", "/", "=", "<", "=="
# ID and NUM are token types
# $ is end-of-input
# EPSILON is the empty string production
# Symbols starting with '#' are action symbols handed to the code generator.

EPSILON = "EPSILON"

NON_TERMINALS = [
	"Program", "DeclarationList", "Declaration", "DeclarationInitial",
	"DeclarationPrime", "VarDeclarationPrime", "VarDeclArrayPrime",
	"FunDeclarationPrime", "TypeSpecifier", "Params", "ParamList",
	"Param", "ParamPrime", "CompoundStmt", "StatementList", "Statement",
	"ElseOpt", "OtherStmt", "IdStatementPrime", "BreakStmt",
	"IterationStmt", "ReturnStmt", "ReturnStmtPrime", "Expression",
	"B", "H", "SimpleExpressionZegond", "SimpleExpressionPrime",
	"C", "Relop", "AdditiveExpression", "AdditiveExpressionPrime",
	"AdditiveExpressionZegond", "D", "Addop", "Term", "TermPrime",
	"TermZegond", "G", "Mulop", "SignedFactor", "SignedFactorPrime",
	"SignedFactorZegond", "Factor", "VarCallPrime", "VarPrime",
	"FactorPrime", "FactorZegond", "Args", "ArgList", "ArgListPrime",
	"GotoStmt", "SwitchStmt", "CaseList", "Case", "Constant", "DefaultOpt"
]


def is_action(symbol):
	return symbol[0] == "#"


# The C-minus grammar of assignment II, augmented with action symbols only.
GRAMMAR = {
	"Program": [["DeclarationList"]],
	"DeclarationList": [["Declaration", "DeclarationList"], [EPSILON]],
	"Declaration": [["DeclarationInitial", "DeclarationPrime"]],
	"DeclarationInitial": [["TypeSpecifier", "ID", "#decl_id"]],
	"DeclarationPrime": [["FunDeclarationPrime"], ["VarDeclarationPrime"]],
	"VarDeclarationPrime": [
		["#var_decl", ";"],
		["[", "NUM", "#pnum", "]", "#array_decl", "VarDeclArrayPrime"],
		["=", "#var_decl", "#push_decl_var", "Expression", "#assign", "#pop", ";"]],
	"VarDeclArrayPrime": [
		[";"],
		["=", "#push_decl_var", "Expression", "#assign", "#pop", ";"]],
	"FunDeclarationPrime": [["(", "#func_begin", "Params", ")", "#func_prologue", "CompoundStmt", "#func_end"]],
	"TypeSpecifier": [["int", "#ptype"], ["void", "#ptype"]],
	"Params": [["int", "#ptype", "ID", "#decl_id", "ParamPrime", "ParamList"], ["void"]],
	"ParamList": [[",", "Param", "ParamList"], [EPSILON]],
	"Param": [["DeclarationInitial", "ParamPrime"]],
	"ParamPrime": [["[", "]", "#param_array"], ["#param_scalar", EPSILON]],
	"CompoundStmt": [["{", "DeclarationList", "StatementList", "}"]],
	"StatementList": [["Statement", "StatementList"], [EPSILON]],
	"Statement": [["if", "(", "Expression", ")", "#save_if", "Statement", "ElseOpt"], ["OtherStmt"]],
	"ElseOpt": [["else", "#else_begin", "Statement", "#else_end"], ["#if_end", EPSILON]],
	"OtherStmt": [["ID", "#stmt_id", "IdStatementPrime"],
				  ["SimpleExpressionZegond", "#pop", ";"],
				  [";"], ["CompoundStmt"], ["IterationStmt"], ["ReturnStmt"],
				  ["BreakStmt"], ["GotoStmt"], ["SwitchStmt"]],
	"IdStatementPrime": [[":", "#label_def", "Statement"], ["#pid_pending", "B", "#pop", ";"]],
	"BreakStmt": [["break", "#break", ";"]],
	"IterationStmt": [["while", "#while_label", "(", "Expression", ")", "#save_while", "Statement", "#while_end"]],
	"ReturnStmt": [["return", "ReturnStmtPrime"]],
	"ReturnStmtPrime": [["#return_void", ";"], ["Expression", "#return_value", ";"]],
	"Expression": [["SimpleExpressionZegond"], ["ID", "#pid", "B"]],
	"B": [["=", "Expression", "#assign"], ["[", "Expression", "]", "#array_index", "H"], ["SimpleExpressionPrime"]],
	"H": [["=", "Expression", "#assign"], ["G", "D", "C"]],
	"SimpleExpressionZegond": [["AdditiveExpressionZegond", "C"]],
	"SimpleExpressionPrime": [["AdditiveExpressionPrime", "C"]],
	"C": [["Relop", "#push_op", "AdditiveExpression", "#do_op"], [EPSILON]],
	"Relop": [["<"], ["=="]],
	"AdditiveExpression": [["Term", "D"]],
	"AdditiveExpressionPrime": [["TermPrime", "D"]],
	"AdditiveExpressionZegond": [["TermZegond", "D"]],
	"D": [["Addop", "#push_op", "Term", "#do_op", "D"], [EPSILON]],
	"Addop": [["+"], ["-"]],
	"Term": [["SignedFactor", "G"]],
	"TermPrime": [["SignedFactorPrime", "G"]],
	"TermZegond": [["SignedFactorZegond", "G"]],
	"G": [["Mulop", "#push_op", "SignedFactor", "#do_op", "G"], [EPSILON]],
	"Mulop": [["*"], ["/"]],
	"SignedFactor": [["+", "Factor", "#unary_plus"], ["-", "Factor", "#unary_minus"], ["Factor"]],
	"SignedFactorPrime": [["FactorPrime"]],
	"SignedFactorZegond": [["+", "Factor", "#unary_plus"], ["-", "Factor", "#unary_minus"], ["FactorZegond"]],
	"Factor": [["(", "Expression", ")"], ["ID", "#pid", "VarCallPrime"], ["NUM", "#pnum"]],
	"VarCallPrime": [["(", "#call_begin", "Args", ")", "#call_end"], ["VarPrime"]],
	"VarPrime": [["[", "Expression", "]", "#array_index"], [EPSILON]],
	"FactorPrime": [["(", "#call_begin", "Args", ")", "#call_end"], [EPSILON]],
	"FactorZegond": [["(", "Expression", ")"], ["NUM", "#pnum"]],
	"Args": [["ArgList"], [EPSILON]],
	"ArgList": [["Expression", "ArgListPrime"]],
	"ArgListPrime": [[",", "Expression", "ArgListPrime"], [EPSILON]],
	"GotoStmt": [["goto", "ID", "#goto", ";"]],
	"SwitchStmt": [["switch", "(", "Expression", ")", "#switch_begin", "{", "CaseList", "DefaultOpt", "}", "#switch_end"]],
	"CaseList": [["Case", "CaseList"], [EPSILON]],
	"Case": [["case", "Constant", ":", "#case_label", "StatementList"]],
	"Constant": [["NUM", "#pnum"]],
	"DefaultOpt": [["default", ":", "#default_label", "StatementList"], [EPSILON]],
}

# Compute FIRST sets dynamically from the grammar
FIRST = {nt: set() for nt in NON_TERMINALS}
changed = True
while changed:
	changed = False
	for nt, alts in GRAMMAR.items():
		for alt in alts:
			first_of_alt = set()
			can_be_epsilon = True
			for sym in alt:
				if is_action(sym):
					continue
				if sym == EPSILON:
					first_of_alt.add(EPSILON)
					break
				elif sym in NON_TERMINALS:
					first_of_alt |= (FIRST[sym] - {EPSILON})
					if EPSILON not in FIRST[sym]:
						can_be_epsilon = False
						break
				else:
					first_of_alt.add(sym)
					can_be_epsilon = False
					break
			if can_be_epsilon:
				first_of_alt.add(EPSILON)

			orig_len = len(FIRST[nt])
			FIRST[nt] |= first_of_alt
			if len(FIRST[nt]) > orig_len:
				changed = True

# Compute FOLLOW sets dynamically from the grammar
FOLLOW = {nt: set() for nt in NON_TERMINALS}
FOLLOW["Program"].add("$")

changed = True
while changed:
	changed = False
	for nt, alts in GRAMMAR.items():
		for alt in alts:
			for i, sym in enumerate(alt):
				if is_action(sym):
					continue
				if sym in NON_TERMINALS:
					# B is sym. Find FIRST of beta = alt[i+1:]
					first_of_beta = set()
					can_be_epsilon = True
					for next_sym in alt[i+1:]:
						if is_action(next_sym):
							continue
						if next_sym in NON_TERMINALS:
							first_of_beta |= (FIRST[next_sym] - {EPSILON})
							if EPSILON not in FIRST[next_sym]:
								can_be_epsilon = False
								break
						else:
							first_of_beta.add(next_sym)
							can_be_epsilon = False
							break
					if can_be_epsilon:
						first_of_beta.add(EPSILON)

					orig_len = len(FOLLOW[sym])
					FOLLOW[sym] |= (first_of_beta - {EPSILON})
					if EPSILON in first_of_beta:
						FOLLOW[sym] |= FOLLOW[nt]
					if len(FOLLOW[sym]) > orig_len:
						changed = True

NON_TERMINAL_SET = set(NON_TERMINALS)


def build_parse_table():
	table = {}

	for nt in NON_TERMINALS:
		table[nt] = {}

	for nt, alternatives in GRAMMAR.items():
		for alt in alternatives:
			# Compute FIRST of this alternative
			first_of_alt = set()
			can_be_epsilon = True
			for sym in alt:
				if is_action(sym):
					continue
				if sym == EPSILON:
					first_of_alt.add(EPSILON)
					break
				elif sym in NON_TERMINAL_SET:
					first_of_alt |= (FIRST[sym] - {EPSILON})
					if EPSILON not in FIRST[sym]:
						can_be_epsilon = False
						break
				else:
					# Terminal
					first_of_alt.add(sym)
					can_be_epsilon = False
					break

			if can_be_epsilon and EPSILON not in first_of_alt:
				first_of_alt.add(EPSILON)

			# For each terminal in FIRST(alt), add to table
			for terminal in first_of_alt:
				if terminal != EPSILON:
					table[nt][terminal] = alt

			# If EPSILON in FIRST(alt), add for each terminal in FOLLOW(nt)
			if EPSILON in first_of_alt:
				for terminal in FOLLOW[nt]:
					if terminal not in table[nt]:
						table[nt][terminal] = alt

	# Add synch entries: for each NT, for each terminal in FOLLOW(NT),
	# if there is no production, mark as synch
	for nt in NON_TERMINALS:
		for terminal in FOLLOW[nt]:
			if terminal not in table[nt]:
				table[nt][terminal] = "synch"

	return table
