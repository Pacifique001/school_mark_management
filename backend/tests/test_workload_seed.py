from app.cli.seed_workload import WORKLOAD_TEACHERS, WORKLOAD_SUBJECTS, _make_username


def test_workload_teachers_count_and_subjects():
    assert len(WORKLOAD_TEACHERS) == 50  # #1-#24, #26-#51
    usernames = set()
    for no, full_name, _qual, load in WORKLOAD_TEACHERS:
        uname = _make_username(full_name, no)
        assert uname not in usernames, f"Duplicate username generated: {uname}"
        usernames.add(uname)
        assert len(load) > 0, f"Teacher #{no} {full_name} has empty workload"
        for subj_code, class_list in load:
            assert subj_code in WORKLOAD_SUBJECTS, f"Unknown subject code: {subj_code}"
            assert len(class_list) > 0, f"Empty class list for {subj_code} on teacher #{no}"
