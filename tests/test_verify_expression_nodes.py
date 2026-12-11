"""Suspect expressions as the model wrote them in the 47-case rounds (r1 to r3): three shapes that are not one
expression (a list with commas, a comprehension clause, two statements). Plan item 28."""

import ast

from research_pipeline.verify.astutil import expression_nodes

FUNCTION = '''
def cmd_bat(self, args):
    for id in range(9):
        print('Bat%u' % (id + 1, self.per_cell[id], self.numcells(id), self.current_battery[id]))


def find(output_json):
    return [i["name"] for i in output_json if i["link_type"] == "can"]


def connect(self):
    resp = self.sock.read(4)
    assert resp[0] == 32 and resp[1] == 2
    if resp[3] != 0:
        raise ValueError(resp[3])
'''
TREE = ast.parse(FUNCTION)
CMD_BAT, FIND, CONNECT = TREE.body


def texts(nodes):
    return sorted(ast.unparse(n) for n in nodes)


def test_one_expression_still_matches():
    assert texts(expression_nodes(CMD_BAT, "self.per_cell[id]")) == ["self.per_cell[id]"]


def test_comma_list_matches_every_element():
    nodes = expression_nodes(CMD_BAT, "self.per_cell[id], self.numcells(id), self.current_battery[id]")
    assert texts(nodes) == ["self.current_battery[id]", "self.numcells(id)", "self.per_cell[id]"]


def test_comma_list_with_a_missing_element_matches_nothing():
    assert expression_nodes(CMD_BAT, "self.per_cell[id], self.not_there[id]") == []


def test_real_tuple_in_the_code_still_matches_as_a_tuple():
    nodes = expression_nodes(CMD_BAT, "(id + 1, self.per_cell[id], self.numcells(id), self.current_battery[id])")
    assert texts(nodes) == ["(id + 1, self.per_cell[id], self.numcells(id), self.current_battery[id])"]


def test_comprehension_clause_gives_the_comprehension():
    nodes = expression_nodes(FIND, "for i in output_json if i['link_type'] == 'can'")
    assert [type(n).__name__ for n in nodes] == ["ListComp"]


def test_comprehension_clause_that_is_not_in_the_code_matches_nothing():
    assert expression_nodes(FIND, "for i in output_json if i['link_type'] == 'udp'") == []


def test_two_consecutive_statements_match_both():
    nodes = expression_nodes(CONNECT, "resp = self.sock.read(4)\n    assert resp[0] == 32 and resp[1] == 2")
    assert texts(nodes) == ["assert resp[0] == 32 and resp[1] == 2", "resp = self.sock.read(4)"]


def test_statements_in_the_wrong_order_match_nothing():
    assert expression_nodes(CONNECT, "assert resp[0] == 32 and resp[1] == 2\nresp = self.sock.read(4)") == []


def test_statements_that_are_not_next_to_each_other_match_nothing():
    assert expression_nodes(CONNECT, "resp = self.sock.read(4)\nif resp[3] != 0:\n    raise ValueError(resp[3])") == []
