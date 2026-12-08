"""Use a known ray to interrupt a raven swarm before it blinds the digger."""

import nle.nethack as nh


def action(dive):
    # hypothesis: spending a known magic-missile or sleep charge on close
    # ravens before blindness preserves the sight needed to engrave and dig,
    # instead of saving the wand until their repeated attacks become lethal.
    agent = dive.agent
    prop = agent.character.prop
    if (not dive.on_medusa_level() or prop.blind or prop.hallu or prop.confusion
            or prop.stun or prop.polymorph or agent.no_free_hand()):
        return None
    bl = agent.blstats
    if (bl.hitpoints < 0.5 * bl.max_hitpoints or dive._in_own_pit()
            or dive._dig_wand() is not None
            or (agent.inventory.engraving_below_me or '').lower() == 'elbereth'):
        return None
    key = agent.current_level().key()
    if getattr(dive, '_raven_ray_uses', {}).get(key, 0) >= 3:
        return None
    wand = next((item for item in agent.inventory.items
                 if item.is_wand() and item.is_unambiguous()
                 and item.object.name in ('magic missile', 'sleep')
                 and not agent.inventory.is_known_empty(item)), None)
    if wand is None:
        return None
    monsters = agent.get_visible_monsters()
    for monster in monsters:
        _, y, x, mon, _ = monster
        dy, dx = int(y - bl.y), int(x - bl.x)
        if (mon.mname != 'raven' or not 0 < max(abs(dy), abs(dx)) <= 2
                or not (dy == 0 or dx == 0 or abs(dy) == abs(dx))):
            continue
        dy, dx = (dy > 0) - (dy < 0), (dx > 0) - (dx < 0)
        # Reflected rays can travel back past us: check both directions for
        # peaceful monsters and pets before using the wand.
        friends = agent.monster_tracker.peaceful_monster_mask
        unsafe = False
        for distance in range(-8, 9):
            py, px = int(bl.y) + distance * dy, int(bl.x) + distance * dx
            if 0 <= py < friends.shape[0] and 0 <= px < friends.shape[1]:
                unsafe |= bool(friends[py, px] or nh.glyph_is_pet(int(agent.glyphs[py, px])))
        if not unsafe:
            return ('raven_ray', (wand, int(y), int(x)))
    return None


def zap(dive, target):
    agent = dive.agent
    wand, y, x = target
    key = agent.current_level().key()
    uses = dive.__dict__.setdefault('_raven_ray_uses', {})
    uses[key] = uses.get(key, 0) + 1
    direction = agent.calc_direction(agent.blstats.y, agent.blstats.x, y, x,
                                     allow_nonunit_distance=True)
    agent.log(f'RAVEN ray: {wand.object.name} {direction} before digging')
    agent.zap(wand, direction)
