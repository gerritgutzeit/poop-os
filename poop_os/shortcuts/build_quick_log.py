"""Emit an unsigned, instance-independent Quick Log workflow to stdout."""

import argparse
import plistlib
import sys
from contextlib import contextmanager
from uuid import NAMESPACE_URL, uuid5

CODE = r"^QL1 (https://[a-zA-Z0-9.\-:\[\]]+) (p1_[A-Za-z0-9_-]{43})$"
TOKEN = r"^d1_[A-Za-z0-9_-]{43}$"


def uid(name):
    return str(uuid5(NAMESPACE_URL, "poop-os/quick-log/v1/" + name)).upper()


def variable(output):
    return {"WFSerializationType": "WFTextTokenAttachment", "Value": output}


def text(*parts):
    string = ""
    refs = {}
    for part in parts:
        if isinstance(part, str):
            string += part
        else:
            index = len(string.encode("utf-16-le")) // 2
            refs["{%d, 1}" % index] = part
            string += "\ufffc"
    value = {"string": string}
    if refs:
        value["attachmentsByRange"] = refs
    return {"WFSerializationType": "WFTextTokenString", "Value": value}


ENGLISH = {
    "Einrichtungscode aus POOP/OS → System → Quick Log vollständig einfügen.": "Paste the entire setup code from POOP/OS → System → Quick Log.",
    "Kopplung fehlgeschlagen. Neuen Code in POOP/OS erstellen.": "Pairing failed. Create a new code in POOP/OS.",
    "POOP/OS verbunden. Ab jetzt speichert jeder Start einen Eintrag.": "POOP/OS paired. Each future run will save one entry.",
    "Geräteschlüssel ungültig. Gerät in POOP/OS neu einrichten.": "Invalid device key. Pair this device again in POOP/OS.",
    "Kein Standort. Es wurde kein Eintrag erstellt.": "No location available. No entry was created.",
    "Standort unvollständig. Es wurde kein Eintrag erstellt.": "Incomplete location. No entry was created.",
    "Keine Bestätigung. Warteschlange bleibt gespeichert. Gerät in POOP/OS prüfen.": "No confirmation. Pending entries are saved. Check the device in POOP/OS.",
    "POOP/OS · Eintrag gespeichert.": "POOP/OS · Entry saved.",
}


def build(language="de"):

    actions = []

    def step(action, output="Text", **params):
        if action == "notification" and language == "en":
            params["WFNotificationActionBody"] = ENGLISH[
                params["WFNotificationActionBody"]
            ]
        key = uid(f"{len(actions)}/{action}")
        actions.append(
            {
                "WFWorkflowActionIdentifier": "is.workflow.actions." + action,
                "WFWorkflowActionParameters": {"UUID": key, **params},
            }
        )
        return {"OutputUUID": key, "Type": "ActionOutput", "OutputName": output}

    @contextmanager
    def missing(output):
        group = uid(f"if/{len(actions)}")
        step(
            "conditional",
            WFControlFlowMode=0,
            GroupingIdentifier=group,
            WFCondition=101,
            WFInput={"Type": "Variable", "Variable": variable(output)},
        )
        yield
        step("conditional", WFControlFlowMode=2, GroupingIdentifier=group)

    def finish(message):
        step("notification", WFNotificationActionBody=message)
        step("exit")

    def check(value, pattern, message):
        matches = step(
            "text.match",
            "Matches",
            WFMatchTextPattern=pattern,
            WFMatchTextCaseSensitive=True,
            text=text(value),
        )
        with missing(matches):
            finish(message)

    def extract(value, pattern, replacement):
        return step(
            "text.replace",
            "Updated Text",
            WFReplaceTextRegularExpression=True,
            WFReplaceTextFind=pattern,
            WFReplaceTextReplace=replacement,
            WFInput=text(value),
        )

    def read(path):
        return step(
            "documentpicker.open",
            "File",
            WFGetFilePath=path,
            WFFileErrorIfNotFound=False,
            WFShowFilePicker=False,
        )

    def save(path, value):
        step(
            "documentpicker.save",
            WFAskWhereToSave=False,
            WFSaveFileOverwrite=True,
            WFFileDestinationPath=path,
            WFInput=variable(value),
        )

    def as_text(value):
        return step("detect.text", WFInput=variable(value))

    def post(path, bearer, body):
        url = step(
            "url", "URL", WFURLActionURL=text(origin, "/api/v2/quick-log/", path)
        )
        items = [
            {
                "WFKey": text("Content-Type"),
                "WFItemType": 0,
                "WFValue": text("text/plain; charset=utf-8"),
            },
            {
                "WFKey": text("Authorization"),
                "WFItemType": 0,
                "WFValue": text("Bearer ", bearer),
            },
        ]
        response = step(
            "downloadurl",
            "Contents of URL",
            WFHTTPMethod="POST",
            WFURL=text(url),
            WFHTTPBodyType="File",
            WFRequestVariable=variable(body),
            ShowHeaders=True,
            WFHTTPHeaders={
                "WFSerializationType": "WFDictionaryFieldValue",
                "Value": {"WFDictionaryFieldValueItems": items},
            },
        )
        return as_text(response)

    code = step("gettext", WFTextActionText="")
    check(
        code,
        CODE,
        "Einrichtungscode aus POOP/OS → System → Quick Log vollständig einfügen.",
    )
    origin = extract(code, CODE, "$1")
    pairing = extract(code, CODE, "$2")
    # Independent file names even for two profiles on the same Apple account.
    tag = step("hash", "Hash", WFInput=variable(code), WFHashType="SHA256")
    key_path = text("POOP-OS-", tag, "-key.txt")
    queue_path = text("POOP-OS-", tag, "-queue.txt")
    empty = step("gettext", WFTextActionText="QL1")
    key_file = read(key_path)
    with missing(key_file):
        token = post("pair", pairing, empty)
        check(token, TOKEN, "Kopplung fehlgeschlagen. Neuen Code in POOP/OS erstellen.")
        save(key_path, token)
        finish("POOP/OS verbunden. Ab jetzt speichert jeder Start einen Eintrag.")

    token = as_text(key_file)
    check(token, TOKEN, "Geräteschlüssel ungültig. Gerät in POOP/OS neu einrichten.")
    now = step("date", "Date")
    when = step(
        "format.date",
        "Formatted Date",
        WFDateFormatStyle="ISO 8601",
        WFISO8601IncludeTime=True,
        WFDate=text(now),
    )
    location = step("getcurrentlocation", "Current Location")
    with missing(location):
        finish("Kein Standort. Es wurde kein Eintrag erstellt.")
    coords = []
    for field in ("Latitude", "Longitude"):
        coord = step(
            "properties.locations",
            "Details of Locations",
            WFContentItemPropertyName=field,
            WFInput=variable(location),
        )
        with missing(coord):
            finish("Standort unvollständig. Es wurde kein Eintrag erstellt.")
        coords.append(coord)

    number = step(
        "number.random",
        "Random Number",
        WFRandomNumberMinimum="0",
        WFRandomNumberMaximum="999999999999999",
    )
    seed = step("gettext", WFTextActionText=text(number, "|", when, "|", tag))
    hashed = step("hash", "Hash", WFInput=variable(seed), WFHashType="SHA256")
    event = extract(hashed, r"^(.{8})(.{4})(.{3})(.{3})(.{12}).*$", "$1-$2-4$3-8$4-$5")
    # The queue is written before networking. Replays use identical IDs.
    pending = read(queue_path)
    with missing(pending):
        save(queue_path, empty)
    previous = as_text(read(queue_path))
    batch = step(
        "gettext",
        WFTextActionText=text(
            previous, "\n", event, "|", when, "|", coords[0], "|", coords[1]
        ),
    )
    save(queue_path, batch)
    result = post("events", token, batch)
    check(
        result,
        "^QL_OK$",
        "Keine Bestätigung. Warteschlange bleibt gespeichert. Gerät in POOP/OS prüfen.",
    )
    save(queue_path, empty)
    step("vibrate")
    step("notification", WFNotificationActionBody="POOP/OS · Eintrag gespeichert.")

    return dict(
        WFWorkflowActions=actions,
        WFWorkflowIcon=dict(
            WFWorkflowIconStartColor=463140863, WFWorkflowIconGlyphNumber=61440
        ),
        WFWorkflowTypes=[],
        WFWorkflowInputContentItemClasses=[],
        WFWorkflowImportQuestions=[
            dict(
                ActionIndex=0,
                Category="Parameter",
                ParameterKey="WFTextActionText",
                Text="Paste the code from POOP/OS → System → Quick Log. The first run only pairs your device."
                if language == "en"
                else "Einrichtungscode aus POOP/OS → System → Quick Log einfügen. Beim ersten Start wird nur gekoppelt.",
                DefaultValue="",
            )
        ],
        WFWorkflowClientVersion="2600",
        WFWorkflowMinimumClientVersion=900,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", choices=["de", "en"], default="de")
    sys.stdout.buffer.write(
        plistlib.dumps(build(parser.parse_args().language), fmt=plistlib.FMT_BINARY)
    )
