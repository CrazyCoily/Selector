from constraint_engine import parse_goal_to_constraints



out = parse_goal_to_constraints("REMOTE ONSITE JOB PLEASE")
assert len(out["contradictions"]) > 0



if __name__ == "__main__":
    examples = [
        "I want a job in tech, remote preferred, minimum RM4000, like python and sql, low stress please",
        "Looking for an onsite backend role in Kuala Lumpur, full-time, 6k salary preferred, challenging and growth",
        "Part-time design internship, flexible hours, not remote"
    ]
    
    bad_examples = [
    "",
    "idk maybe something chill",
    "REMOTE ONSITE JOB PLEASE",
    "10k salary but low stress and no responsibility and growth",
    ]

    for ex in examples:
        print(ex)
        print(parse_goal_to_constraints(ex))
        print("---")

    for ex in bad_examples:
        print(ex)
        print(parse_goal_to_constraints(ex))
        print("---")