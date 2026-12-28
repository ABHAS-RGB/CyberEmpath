"""CSV schema and CVPEJQ scoring for the 42 core questionnaire items."""

from statistics_engine import calculate
from ml_engine import calculate_ml
import csv
import hashlib
import io
import random
import re
from statistics import fmean


SCENARIOS = (
    "Cyberstalking", "Online harassment", "Cyberbullying", "Online financial fraud",
    "Identity theft", "Non-consensual sharing of private information",
)
DOMAINS = (
    ("Perceived victim suffering", (0, 1)),
    ("Victim credibility", (2,)),
    ("Perceived seriousness", (3,)),
    ("Offender responsibility", (4,)),
    ("Recommended investigative response", (5,)),
    ("Empathic concern", (6,)),
)
ITEMS_PER_SCENARIO = 7
ITEM_COLUMNS = tuple(f"Q{i:02d}" for i in range(1, 43))
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_RESPONSES = 10_000
DATASET_TYPES = ("Synthetic demo", "Pilot", "Main study")
RATING = re.compile(r"[1-7]")


GOOGLE_ITEMS = ('The victim is likely experiencing significant emotional distress.', "The victim's fear in this situation is understandable.", "I believe the victim's account of the incident.", 'The incident should be considered a serious cybercrime.', "The offender should be held responsible for the victim's distress.", 'The incident warrants formal intervention by law-enforcement authorities.', 'I feel concerned about what the victim is experiencing.', 'The victim is likely to experience emotional harm from this incident.', "The victim's reaction to the harassment is understandable.", "I believe the victim's account of the harassment.", 'This type of online harassment is a serious problem.', 'The individuals involved should be held responsible for their actions.', 'The incident warrants reporting to the appropriate authorities or platform.', "I feel concerned about the victim's emotional well-being.", 'The victim is likely experiencing substantial psychological distress.', "The victim's response to the situation is understandable.", "I believe the victim's account of what happened.", 'Cyberbullying of this nature should be considered serious.', 'Those responsible should be held accountable for the harm caused.', 'The incident warrants intervention from school authorities and/or law enforcement when appropriate.', "I feel concerned about the victim's situation.", 'The victim is likely to experience significant distress because of this incident.', "The victim's distress would be understandable.", "I believe the victim's account of the fraud.", 'This incident should be considered a serious cybercrime.', 'The offender should be held responsible for the financial harm caused.', 'The incident warrants formal cybercrime investigation.', "I feel concerned about the victim's financial and emotional consequences.", 'The victim is likely to experience considerable distress.', "The victim's concerns about the incident are understandable.", "I believe the victim's account of the incident.", 'Identity theft of this nature is a serious cybercrime.', 'The offender should be held responsible for the consequences experienced by the victim.', 'The incident warrants formal investigation.', "I feel concerned about the victim's situation.", 'The victim is likely experiencing significant emotional distress.', "The victim's emotional response is understandable.", "I believe the victim's account of the incident.", 'Sharing private information without consent is a serious cybercrime.', 'The person responsible should be held accountable for the harm caused.', 'The incident warrants formal intervention and investigation.', "I feel concerned about the victim's well-being.")
GOOGLE_LABELS = ("Strongly Disagree", "Disagree", "Somewhat Disagree", "Neither Agree nor Disagree", "Somewhat Agree", "Agree", "Strongly Agree")

def google_positions(header):
    positions = [i for i, h in enumerate(header) if h.startswith("Please rate the following statements based on your opinion of the situation: [") and h.endswith("]")]
    items = [re.sub(r"^Row 7(?=I feel)", "", header[i].split(" [", 1)[1][:-1]) for i in positions]
    if tuple(items) != GOOGLE_ITEMS:
        raise ValueError("Google Forms questions do not match the expected 42 items in order. Check the exported form version.")
    return positions

def google_rating(value):
    match = re.fullmatch(r"([1-7])\s*[-–—]+\s*(.+)", value)
    if match and match[2].strip().casefold() == GOOGLE_LABELS[int(match[1])-1].casefold():
        return match[1]
    return value


def make_csv(rows):
    output = io.StringIO(newline="")
    csv.writer(output).writerows(rows)
    return output.getvalue()


def demo_csv():
    rng = random.Random(42)
    rows = [ITEM_COLUMNS]
    for _ in range(24):
        row = []
        for baseline in (5, 4, 5, 5, 5, 6):
            row.extend(max(1, min(7, baseline + rng.randint(-2, 2))) for _ in range(7))
        rows.append(row)
    return make_csv(rows).encode("utf-8")


def parse_responses(raw, demographics=None):
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("Choose a CSV file of 2 MB or less.")
    try:
        content = raw.decode("utf-8-sig")
        reader = csv.reader(io.StringIO(content, newline=""), strict=True)
        header = [name.strip() for name in next(reader, [])]
        google = any(h.startswith("Please rate the following statements") for h in header)
        if google:
            positions = google_positions(header)
        else:
            if len(header) != len(set(header)) or set(header) != set(ITEM_COLUMNS):
                raise ValueError("Use the Q01–Q42 template or the supported Google Forms export.")
            positions = [header.index(name) for name in ITEM_COLUMNS]
        responses = []
        for row in reader:
            if not row:
                continue
            line = reader.line_num
            if len(row) != len(header):
                raise ValueError(f"CSV line {line} must contain the same number of fields as the header.")
            values = [row[index].strip() for index in positions]
            if google:
                values = [google_rating(value) for value in values]
            for item, value in zip(ITEM_COLUMNS, values):
                if not RATING.fullmatch(value):
                    raise ValueError(f"CSV line {line}, {item}: enter a whole number from 1 to 7.")
            responses.append(tuple(map(int, values)))
            if demographics is not None:
                fields = {h.casefold(): v.strip() for h, v in zip(header, row) if h.casefold() in ('age', 'nationality')}
                nationality = fields.get('nationality', '').strip().title() or 'Not provided'
                age = fields.get('age', '')
                age = int(age) if re.fullmatch(r'[0-9]{1,3}', age) and 0 <= int(age) <= 120 else None
                demographics.append((nationality, age))
            if len(responses) > MAX_RESPONSES:
                raise ValueError(f"Use no more than {MAX_RESPONSES:,} responses per file.")
        if not responses:
            raise ValueError("The CSV has no responses. Add at least one complete row.")
        return responses
    except UnicodeDecodeError as error:
        raise ValueError("Save the CSV using UTF-8 encoding and try again.") from error
    except csv.Error as error:
        raise ValueError("The CSV has malformed quoting or an oversized field.") from error


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def analyse(raw, filename, dataset_type):
    demographics = []
    responses = parse_responses(raw, demographics)
    domain_columns = [[] for _ in DOMAINS]
    scenario_columns = [[[] for _ in SCENARIOS] for _ in DOMAINS]
    digest = sha256(raw)
    export = [["Dataset type", "Dataset SHA-256", "Response number", *(label for label, _ in DOMAINS)]]

    for response_number, response in enumerate(responses, 1):
        domain_scores = []
        for domain_index, (_, offsets) in enumerate(DOMAINS):
            scenario_scores = []
            for scenario_index in range(len(SCENARIOS)):
                start = scenario_index * ITEMS_PER_SCENARIO
                score = fmean(response[start + offset] for offset in offsets)
                scenario_columns[domain_index][scenario_index].append(score)
                scenario_scores.append(score)
            domain_score = fmean(scenario_scores)
            domain_columns[domain_index].append(domain_score)
            domain_scores.append(f"{domain_score:.6f}")
        export.append([dataset_type, digest, response_number, *domain_scores])

    groups = {}
    for (nationality, age), response in zip(demographics, responses):
        band = 'Not provided' if age is None else ('Under 18' if age < 18 else '18–24' if age < 25 else '25–34' if age < 35 else '35–44' if age < 45 else '45–54' if age < 55 else '55–64' if age < 65 else '65+')
        key = (nationality, band)
        entry = groups.setdefault(key, {'nationality': nationality, 'age': band, 'count': 0, 'sums': [0.0]*6})
        entry['count'] += 1
        for i, (_, offsets) in enumerate(DOMAINS):
            entry['sums'][i] += fmean(response[start + offset] for start in range(0,42,7) for offset in offsets)
    # Only send demographic cells with at least five records for non-demo data.
    visible = [g for g in groups.values() if dataset_type == 'Synthetic demo' or g['count'] >= 5]
    return {
        "statistics": calculate(responses, DOMAINS, domain_columns),
        "ml": calculate_ml(domain_columns, dataset_type == DATASET_TYPES[0]),
        "demographics": visible, "suppressed": len(responses) - sum(g['count'] for g in visible),
        "filename": filename, "dataset_type": dataset_type, "count": len(responses),
        "size": len(raw), "sha256": digest,
        "domains": [(label, fmean(scores)) for (label, _), scores in zip(DOMAINS, domain_columns)],
        "scenarios": [[fmean(scores) for scores in domain] for domain in scenario_columns],
        "export": make_csv(export),
    }
