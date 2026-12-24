from scripts.phase17c_schema_definition_compare import (
    classify,
    remove_dump_noise,
    split_sql_statements,
)


def test_randomized_dump_guards_are_removed_but_public_schema_is_preserved():
    dump = r"""\restrict source_random_key
CREATE SCHEMA public;
\unrestrict source_random_key
CREATE TABLE public.example (id integer);
"""

    cleaned = remove_dump_noise(dump)
    statements = split_sql_statements(cleaned)

    assert "\\restrict" not in cleaned
    assert "\\unrestrict" not in cleaned
    assert statements[0].lower() == "create schema public"
    assert statements[1].lower().startswith("create table public.example")


def test_concatenated_dump_guard_does_not_hide_public_schema():
    dump = r"""\restrict random_key create schema public;
CREATE TABLE public.example (id integer);
CREATE SCHEMA private;
\unrestrict random_key
"""

    statements = split_sql_statements(remove_dump_noise(dump))

    assert statements[0].lower() == "create schema public"
    assert statements[1].lower().startswith("create table public.example")
    assert statements[2].lower() == "create schema private"
    assert "\\restrict" not in remove_dump_noise(dump)
    assert "\\unrestrict" not in remove_dump_noise(dump)


def test_sql_splitter_keeps_semicolons_inside_dollar_quoted_function():
    dump = """CREATE FUNCTION public.example() RETURNS trigger AS $$
BEGIN
  PERFORM 1;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TABLE public.example_table (id integer);
"""

    statements = split_sql_statements(dump)

    assert len(statements) == 2
    assert "PERFORM 1;" in statements[0]
    assert statements[1].lower().startswith("create table public.example_table")


def test_index_categories_distinguish_explicit_index_from_constraint():
    category, key = classify("create index example_name_idx on public.example (name)")
    assert category == "index"
    assert key == "example_name_idx"

    category, key = classify(
        "alter table only public.example add constraint example_pkey primary key (id)"
    )
    assert category == "constraint"
    assert key == "public.example:example_pkey"
