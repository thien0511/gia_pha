from django.db.models import Q

from genealogy.models import Marriage, ParentChild, Person


def active_people():
    return Person.objects.filter(deleted_at__isnull=True)


def _birth_order(person):
    """Sắp người có năm sinh trước, từ lớn tuổi đến nhỏ tuổi."""
    return (
        person.birth_year is None,
        person.birth_year or 0,
        person.full_name.casefold(),
        str(person.pk),
    )


def relationships_for(person):
    parent_links = list(
        person.parent_links.filter(parent__deleted_at__isnull=True).select_related("parent")
    )
    parent_links.sort(key=lambda link: _birth_order(link.parent))
    parents = []
    for link in parent_links:
        parent = link.parent
        parent.relationship_id = link.pk
        parent.relationship_is_adoptive = (
            link.relationship_type == ParentChild.RelationshipType.ADOPTIVE
        )
        if parent.relationship_is_adoptive:
            if parent.gender == Person.Gender.MALE:
                parent.relationship_label = "Cha nuôi"
            elif parent.gender == Person.Gender.FEMALE:
                parent.relationship_label = "Mẹ nuôi"
            else:
                parent.relationship_label = "Cha/mẹ nuôi"
        else:
            parent.relationship_label = ""
        parents.append(parent)

    child_links = list(
        person.child_links.filter(child__deleted_at__isnull=True).select_related("child")
    )
    child_links.sort(key=lambda link: _birth_order(link.child))
    children = []
    for link in child_links:
        child = link.child
        child.relationship_id = link.pk
        child.relationship_is_adoptive = (
            link.relationship_type == ParentChild.RelationshipType.ADOPTIVE
        )
        child.relationship_label = "Con nuôi" if child.relationship_is_adoptive else ""
        children.append(child)
    marriages = Marriage.objects.filter(spouse_one=person) | Marriage.objects.filter(spouse_two=person)
    spouse_relations = [
        (marriage, marriage.other_spouse(person))
        for marriage in marriages.select_related("spouse_one", "spouse_two")
    ]
    spouse_relations = [
        relation for relation in spouse_relations if relation[1].deleted_at is None
    ]
    spouse_relations.sort(
        key=lambda relation: (relation[0].wife_order, _birth_order(relation[1]))
    )
    wife_count_by_husband = {}
    for marriage, _ in spouse_relations:
        husband = marriage.husband
        if husband is None or husband.pk in wife_count_by_husband:
            continue
        husband_marriages = (
            Marriage.objects.filter(Q(spouse_one=husband) | Q(spouse_two=husband))
            .select_related("spouse_one", "spouse_two")
        )
        wife_count_by_husband[husband.pk] = sum(
            1
            for husband_marriage in husband_marriages
            if husband_marriage.wife is not None
            and husband_marriage.wife.deleted_at is None
        )
    spouses = []
    for marriage, spouse in spouse_relations:
        wife = marriage.wife
        spouse.marriage_id = marriage.pk
        spouse.can_edit_wife_order = wife is not None
        husband = marriage.husband
        show_wife_rank = (
            wife is not None
            and husband is not None
            and wife_count_by_husband.get(husband.pk, 0) > 1
        )
        if show_wife_rank:
            if wife.pk == person.pk:
                person.wife_rank_label = marriage.wife_order_label
            if wife.pk == spouse.pk:
                spouse.wife_rank_label = marriage.wife_order_label
        spouses.append(spouse)
    return {"parents": parents, "children": children, "spouses": spouses}


def descendant_generations(root, max_generations=None):
    if not root:
        return []
    generations = [[root]]
    seen = {root.pk}
    current = [root]
    while current and (max_generations is None or len(generations) < max_generations):
        links = ParentChild.objects.filter(parent__in=current, child__deleted_at__isnull=True).select_related("child")
        next_generation = []
        for link in links.order_by("child__birth_year", "child__full_name"):
            if link.child_id not in seen and link.child.is_clan_member:
                seen.add(link.child_id)
                next_generation.append(link.child)
        if not next_generation:
            break
        generations.append(next_generation)
        current = next_generation
    return generations


def family_chart_data(root):
    """Trả dữ liệu family-chart chỉ gồm hậu duệ của thủy tổ và vợ/chồng."""
    if not root:
        return []
    people = {person.pk: person for person in active_people()}
    if root.pk not in people:
        return []
    parent_links = list(
        ParentChild.objects.filter(parent_id__in=people, child_id__in=people).values_list(
            "parent_id", "child_id", "relationship_type"
        )
    )
    marriage_links = list(
        Marriage.objects.filter(spouse_one_id__in=people, spouse_two_id__in=people).values_list(
            "spouse_one_id", "spouse_two_id", "wife_order"
        )
    )
    all_children = {}
    for parent_id, child_id, _ in parent_links:
        all_children.setdefault(parent_id, []).append(child_id)
    for child_ids in all_children.values():
        child_ids.sort(key=lambda child_id: _birth_order(people[child_id]))

    descendant_order = []
    descendant_ids = set()
    queue = [root.pk]
    while queue:
        person_id = queue.pop(0)
        if person_id in descendant_ids:
            continue
        descendant_ids.add(person_id)
        descendant_order.append(person_id)
        for child_id in all_children.get(person_id, []):
            if people[child_id].is_clan_member and child_id not in descendant_ids:
                queue.append(child_id)

    spouses_by_person = {}
    spouse_orders = {}
    for first_id, second_id, wife_order in marriage_links:
        spouses_by_person.setdefault(first_id, []).append(second_id)
        spouses_by_person.setdefault(second_id, []).append(first_id)
        spouse_orders[(first_id, second_id)] = wife_order
        spouse_orders[(second_id, first_id)] = wife_order
    for person_id, spouse_ids in spouses_by_person.items():
        spouse_ids.sort(
            key=lambda spouse_id: (
                spouse_orders[(person_id, spouse_id)],
                _birth_order(people[spouse_id]),
            )
        )
    included_order = []
    included_ids = set()
    for person_id in descendant_order:
        if person_id not in included_ids:
            included_ids.add(person_id)
            included_order.append(person_id)
        for spouse_id in spouses_by_person.get(person_id, []):
            if spouse_id not in included_ids:
                included_ids.add(spouse_id)
                included_order.append(spouse_id)

    parents_by_child = {}
    children_by_parent = {}
    parent_types_by_child = {}
    child_types_by_parent = {}
    for parent_id, child_id, relationship_type in parent_links:
        if parent_id in included_ids and child_id in included_ids:
            parents_by_child.setdefault(child_id, []).append(str(parent_id))
            children_by_parent.setdefault(parent_id, []).append(str(child_id))
            parent_types_by_child.setdefault(child_id, {})[str(parent_id)] = relationship_type
            child_types_by_parent.setdefault(parent_id, {})[str(child_id)] = relationship_type
    people_by_string_id = {str(person_id): person for person_id, person in people.items()}
    for parent_id, child_ids in children_by_parent.items():
        child_ids.sort(key=lambda child_id: _birth_order(people_by_string_id[child_id]))

    data = []
    wife_labels = {}
    wife_orders = {}
    wife_count_by_husband = {}
    for first_id, second_id, _ in marriage_links:
        first = people[first_id]
        second = people[second_id]
        if first.gender == Person.Gender.MALE and second.gender == Person.Gender.FEMALE:
            husband_id = first_id
        elif second.gender == Person.Gender.MALE and first.gender == Person.Gender.FEMALE:
            husband_id = second_id
        else:
            continue
        wife_count_by_husband[husband_id] = wife_count_by_husband.get(husband_id, 0) + 1
    for first_id, second_id, wife_order in marriage_links:
        first = people[first_id]
        second = people[second_id]
        if first.gender == Person.Gender.MALE and second.gender == Person.Gender.FEMALE:
            husband_id, wife_id = first_id, second_id
        elif second.gender == Person.Gender.MALE and first.gender == Person.Gender.FEMALE:
            husband_id, wife_id = second_id, first_id
        else:
            continue
        if husband_id in descendant_ids and wife_count_by_husband.get(husband_id, 0) > 1:
            wife_labels[wife_id] = "Vợ cả" if wife_order == 1 else f"Vợ {wife_order}"
            wife_orders[wife_id] = wife_order
    for person_id in included_order:
        person = people[person_id]
        gender = "F" if person.gender == Person.Gender.FEMALE else "M"
        parent_relationship_types = parent_types_by_child.get(person_id, {})
        data.append(
            {
                "id": str(person.pk),
                "data": {
                    "gender": gender,
                    "full name": person.full_name,
                    "biography": person.biography,
                    "birthday": person.lifespan,
                    "birth year": person.birth_year,
                    "memorial date": person.memorial_date_label,
                    "wife order": wife_orders.get(person_id),
                    "wife label": wife_labels.get(person_id, ""),
                    "adopted": ParentChild.RelationshipType.ADOPTIVE
                    in parent_relationship_types.values(),
                    "parent relationship types": parent_relationship_types,
                    "child relationship types": child_types_by_parent.get(person_id, {}),
                },
                "rels": {
                    "parents": parents_by_child.get(person.pk, []),
                    "spouses": [
                        str(spouse_id)
                        for spouse_id in spouses_by_person.get(person.pk, [])
                        if spouse_id in included_ids
                    ],
                    "children": children_by_parent.get(person.pk, []),
                },
            }
        )
    return data
