from minecraft_remote import MinecraftRemoteTargetError
from minecraft_remote.easy import mc

MAX_LOGS = 4

mc.resume_game()
log = mc.nearest_block("*_log", radius=12)

if log is None:
    mc.chat("No tree nearby")
else:
    mc.walk_to(log)

    chopped = 0
    for round_number in range(MAX_LOGS):
        print("Round", round_number + 1)
        log = mc.nearest_block("*_log", radius=4)
        if log is None:
            mc.chat("No more logs close by")
            break
        try:
            mc.walk_to(log)
            mc.mine_block(log)
            chopped = chopped + 1
        except MinecraftRemoteTargetError:
            mc.chat("I cannot reach the next log, so I will stop here")
            break

    mc.chat("Chopped", chopped, "logs")
