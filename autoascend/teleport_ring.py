"""Make room for teleport control instead of abandoning the teleport route."""

from nle.nethack import actions as A


# hypothesis: replacing a worn ring when both fingers are occupied lets a
# prepared controlled-level-teleport route proceed instead of stalling until death.
def replacement(agent, worn):
    """Choose a removable ring, retaining known levitation for terrain safety."""
    failed = getattr(agent, '_tele_ring_remove_failed', {})
    choices = []
    for ring in worn:
        if ring.is_unambiguous() and ring.object.name == 'levitation':
            continue
        if ring.status == ring.CURSED:
            continue
        key = tuple(ring.glyphs)
        if failed.get(key) == ring.status:
            continue
        # Prefer a known noncursed ring; among those, keep known useful effects
        # in preference to an unidentified ring left on by a previous test.
        choices.append((ring.status == ring.UNKNOWN, ring.is_unambiguous(), ring))
    if not choices:
        # Reuse the route's existing blessed remove-curse wish/read sequence.
        # Skipping levitation alone is not evidence of a curse.
        if any(r.status == r.CURSED or failed.get(tuple(r.glyphs)) == r.status for r in worn):
            agent._tele_puton_blocked = True
        return None
    return min(choices, key=lambda choice: choice[:2])[2]


def remove_for_control(agent, ring):
    """One removal attempt, refreshing inventory and remembering refusals."""
    key = tuple(ring.glyphs)
    letter = agent.inventory.items.get_letter(ring)
    agent.log(f'TELEPORT route: removing {ring.text!r} to make room for teleport control')
    # A previous Castle lift test may have left this ring on. Retrying that
    # experiment must not immediately take the reserved finger back again.
    castle = agent.global_logic.dive.castle
    castle._tested.update(ring.glyphs)

    def gen():
        if 'What do you want to remove?' in agent.single_message:
            yield letter

    with agent.atom_operation():
        agent.step(A.Command.REMOVE, gen())
    message = agent.message or ''
    agent.inventory.items.update(force=True)
    remaining = next((i for i in agent.inventory.items
                      if tuple(i.glyphs) == key and i.equipped), None)
    if remaining is not None:
        failed = agent.__dict__.setdefault('_tele_ring_remove_failed', {})
        failed[key] = remaining.status
        if 'cannot remove your gloves' in message or 'cannot free your weapon hand' in message:
            agent._tele_puton_blocked = True
    agent.log(f'TELEPORT route: ring removal -> {message[:160]!r}')


def after_uncursing(agent):
    """A curse-removal action makes a previously refused ring worth retrying."""
    agent._tele_ring_remove_failed = {}
