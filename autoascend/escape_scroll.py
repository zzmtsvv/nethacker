"""Emergency scroll preparation shared by the Monk's nhbot dive strategies."""

import re

from nle.nethack import actions


def prepare_escape_scroll(dive):
    # hypothesis: replacing the Valley's spent teleport scroll before digging gives the Monk an escape from minotaurs.
    from nhbot import power_route

    agent = dive.agent
    level = agent.current_level().key()
    prop = agent.character.prop
    if dive.escape_scroll_attempt == level or prop.blind or prop.confusion or prop.stun or prop.hallu or prop.polymorph:
        return False
    if power_route.TELE_SCROLL not in agent.inventory.item_manager.object_to_glyph or power_route.tele_scrolls(agent):
        return False
    materials = _materials(dive)
    if materials is None or dive._near_hostiles(5) or dive._mino_alert():
        return False
    dive.escape_scroll_attempt = level
    _write(agent, materials, 'teleportation')
    return True


def mapping_strategy(dive):
    """Survey a blocked descent once, before exploring the surrounding maze."""
    # hypothesis: mapping Gehennom before exploring lets the Monk find stairs or dry dig sites before monsters close in.
    from nhbot import power_route
    from nhbot.character import Character
    from nhbot.strategy import Strategy
    from nhbot.valley_walk import MM_SCROLL

    agent = dive.agent
    attempted = set()

    def mapping_scroll():
        return next((item for item in dive.walker._mm_scrolls()
                     if not power_route.known_cursed(item) and 'unpaid' not in item.text), None)

    def plan():
        if not dive.in_gehennom() or dive.in_valley() or agent.character.role != Character.MONK:
            yield False
            return
        level = agent.current_level().key()
        prop = agent.character.prop
        if (level in attempted or prop.blind or prop.confusion or prop.stun or prop.hallu or prop.polymorph
                or dive._in_own_pit() or dive.levitating()):
            yield False
            return
        scroll = mapping_scroll()
        materials = None
        if scroll is None:
            if MM_SCROLL in agent.inventory.item_manager.object_to_glyph:
                materials = _materials(dive)
            if materials is None:
                yield False
                return
        stats = agent.blstats
        if (dive._near_hostiles(5) or dive._mino_alert() or dive.down_targets()
                or (dive._diggable_spot(stats.y, stats.x) and (dive.digging_tool() or dive.digging_wand()))):
            yield False
            return
        yield True
        attempted.add(level)
        if scroll is None:
            _write(agent, materials, 'magic mapping')
            scroll = mapping_scroll()
        if scroll is not None and agent.current_level().key() == level and not dive._near_hostiles(3):
            agent.global_logic.mino._read(scroll, 'map Gehennom exits')

    return Strategy(plan)


def _materials(dive):
    from nhbot import objects, power_route
    agent = dive.agent
    items = agent.inventory.items
    marker_type = objects.from_name('magic marker')
    marker = next((item for item in items if item.is_unambiguous() and item.object == marker_type
                   and not power_route.known_cursed(item) and 'unpaid' not in item.text), None)
    paper = next((item for item in items if item.is_unambiguous() and item.object == power_route.BLANK_SCROLL
                  and 'uncursed' in item.text and 'unpaid' not in item.text), None)
    if marker is None or paper is None:
        return None
    charges = re.search(r'\(\d+:(\d+)\)', marker.text)
    if charges and int(charges[1]) < 10:
        return None
    return items.get_letter(marker), items.get_letter(paper)


def _write(agent, materials, name):
    marker_letter, paper_letter = materials

    def write():
        if 'What do you want to use or apply?' not in agent.single_message:
            return
        yield marker_letter
        if 'What do you want to write on?' not in agent.single_message:
            return
        yield paper_letter
        if 'What type of scroll do you want to write?' in agent.single_message:
            yield from name + '\r'

    agent.log(f'DIVE writing {name}')
    with agent.atom_operation():
        agent.step(actions.Command.APPLY, write())
        agent.inventory.items.update(force=True)
