"""Choose how to enter a possible Medusa level on the Monk's dive."""


def prepare_potion_passage(dive):
    """Start a guarded dig instead of taking the stairs, keeping possible lift for the moat.

    A hole can skip Medusa or land away from the wet stair island. Remember the
    potion appearances so the Castle can wait out that lift in the courtyard
    after zapping the back door open. Without a door wand, keep the stairs.
    """
    # hypothesis: protecting temporary levitation for the Castle moat helps the Monk reach the Valley.
    from nhbot.character import Character
    from nhbot.dive_logic import MEDUSA_MIN_DEPTH
    from nhbot.level import Level

    agent = dive.agent
    stats = agent.blstats
    if (agent.character.role != Character.MONK or not dive.diving or dive.medusa_level is not None
            or agent.current_level().dungeon_number != Level.DUNGEONS_OF_DOOM
            or stats.depth + 1 < MEDUSA_MIN_DEPTH or dive.levitating() or dive._lift_ring() is not None
            or not dive._diggable_spot(stats.y, stats.x) or dive._near_hostiles(5)):
        return False
    lift = {('potion', item.glyphs[0]) for _, item in dive._potion_lift_candidates()}
    if not lift or not any(dive.castle._usable_wand(item, name) for item in agent.inventory.items
                           for name in ('striking', 'digging', 'opening')):
        return False
    dive.castle.reserved_lift.update(lift)
    agent.log('DIVE guarded dig to reserve possible lift for the Castle moat')
    if not agent.character.prop.blind and not agent.inventory.engraving_below_me and agent.can_engrave():
        agent.engrave('Elbereth')
    return True
