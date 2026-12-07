class TreeNode:
	def __init__(self, name):
		self.name = name
		self.children = []

	def add_child(self, child):
		self.children.append(child)
		return child


def format_tree(root):
	lines = []
	_format_node(root, "", True, lines, is_root=True)
	return lines


def _format_node(node, prefix, is_last, lines, is_root=False):
	if is_root:
		lines.append(node.name)
	else:
		connector = "└── " if is_last else "├── "
		lines.append(prefix + connector + node.name)

	if not is_root:
		child_prefix = prefix + ("    " if is_last else "│   ")
	else:
		child_prefix = ""

	for i, child in enumerate(node.children):
		is_last_child = (i == len(node.children) - 1)
		_format_node(child, child_prefix, is_last_child, lines)
