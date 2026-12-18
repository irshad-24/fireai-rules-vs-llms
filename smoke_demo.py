from streamlit.testing.v1 import AppTest

app = AppTest.from_file("dashboard.py", default_timeout=60).run()


def check():
    assert not app.exception, app.exception


check()
assert not app.text_area[0].value and not app.checkbox
app.text_area[0].set_value("I earn ₹18 lakh annually.").run()
check()
assert app.info and not app.checkbox
app.text_input[0].set_value("I am 32 years old, Indian resident, no deductions.")
app.button[1].click().run()
check()
assert not app.checkbox[0].value
app.checkbox[0].check().run()
check()
assert len(app.metric) == 13
app.text_area[0].set_value(
    "Meri umar 27 hai, main resident hoon. Meri salary 13.5 LPA hai, koi deduction nahi."
).run()
check()
assert not app.checkbox[0].value and len(app.metric) == 10
app.text_area[0].set_value(
    "resident age 35 salary 15 lakh 80C 1 lakh and 80D 25000 no other deductions"
).run()
check()
assert "80D" in app.info[0].value and not app.checkbox
for name in ["Hinglish", "HRA", "Missing details", "Conflicting salary", "Deductions"]:
    app.selectbox[0].select(name).run()
    check()
    if name in ["Missing details", "Conflicting salary"]:
        assert app.info
    else:
        assert not app.checkbox[0].value
        app.checkbox[0].check().run()
        check()
assert [m.value for m in app.metric[:3]] == ["₹1,95,000", "₹1,30,000", "₹65,000"]
app.radio[0].set_value(2025).run()
assert app.metric[1].value == "₹97,500"
app.button[0].click().run()
check()
assert app.text_area[0].value == "" and not app.checkbox
print(
    "Custom profile, follow-up, editing, confirmation, reset, years and presets passed"
)
for name in app.selectbox[1].options:
    app.selectbox[1].select(name).run()
    check()
app.selectbox[2].select("Type change").run()
app.number_input[0].set_value(1.0).run()
check()
assert app.metric[-1].value == "$29.20"
print("All 12 checks, benchmark filter and hypothetical price passed")
