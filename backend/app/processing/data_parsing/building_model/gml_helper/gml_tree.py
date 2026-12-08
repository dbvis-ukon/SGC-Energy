from collections import defaultdict

from lxml import etree
from lxml.etree import _Element


def prettyprint(element, **kwargs):
    xml = etree.tostring(element, pretty_print=True, **kwargs)
    print(xml.decode(), end='')


def qname(el: _Element):
    q = etree.QName(el)
    return q.namespace, q.localname


def make_tree() -> dict:
    return defaultdict(make_tree)


def build_structure_tree(root_el: _Element) -> dict:
    tree: dict = make_tree()

    def walk(el: _Element, node: dict):
        for child in el:
            ns, name = qname(child)
            walk(child, node[name])

    walk(root_el, tree)
    return tree


def merge_trees(target: dict, source: dict):
    """
    Merge `source` tree into `target` tree in-place.
    Existing branches are preserved; new ones are added.
    """
    for key, source_subtree in source.items():
        target_subtree = target[key]  # auto-creates if missing
        merge_trees(target_subtree, source_subtree)


def print_tree(tree: dict, indent: int = 0):
    for k, v in tree.items():
        print("  " * indent + f"- {k}")
        print_tree(v, indent + 1)
