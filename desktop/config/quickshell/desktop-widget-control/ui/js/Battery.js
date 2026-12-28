// Linux power_supply exposes microamps and microvolts, or microwatts.
function parse(text) {
    var fields = {};
    text.split("\n").forEach(function (line) {
        var m = /^POWER_SUPPLY_(CAPACITY|STATUS|POWER_NOW|CURRENT_NOW|VOLTAGE_NOW|PRESENT)=(.*)$/.exec(line);
        if (m) fields[m[1]] = m[2].trim();
    });
    function num(k) {
        var v = fields[k];
        return v && /^-?[0-9]+$/.test(v) && isFinite(Number(v)) ? Number(v) : null;
    }
    var pct = num("CAPACITY"), p = num("POWER_NOW"), i = num("CURRENT_NOW"), v = num("VOLTAGE_NOW");
    if (fields.PRESENT === "0" || pct === null || pct < 0 || pct > 100)
        return { pct: -1, watts: -1, mode: "missing" };
    var watts = p !== null ? Math.abs(p) / 1e6 : i !== null && v > 0 ? Math.abs(i * v) / 1e12 : -1;
    var mode = { "Charging": "charging", "Discharging": "use", "Not charging": "idle", "Full": "full" }[fields.STATUS];
    return { pct: pct, watts: watts, mode: mode || "unknown" };
}
