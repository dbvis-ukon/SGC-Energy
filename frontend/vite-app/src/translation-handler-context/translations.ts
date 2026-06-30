// translationLookup:

export const translationLookup = {
    "de-DE": {
        header: {
            title:          "Smart Green City: ",
            subtitle:       "Energieplanung im Quartier",
            switch_locale:  "Switch to English 🇬🇧",

        },

        homepage: {
            title:          "Startseite",
            short_title:    "Start",

            project_descr_pre:       "Die Webseite wird im Rahmen des Smart Green City Projekts ",
            project_descr_highlight: "Energieplanung im Quartier",
            project_descr_post:      " entwickelt",
            label_retrofit: "Sanierung",
            label_scenario: "Szenarien",
            retrofit:       "Der Sanierungsrechner analysiert den zukünftigen Energiebedarf einzelner Gebäude. Vergleiche, wie sich verschiedene Sanierungsmaßnahmen sowohl auf den Energiebedarf als auch auf die Investitionskosten auswirken.",
            scenario:       "Die Szenarienkarte zeigt, wie sich verschiedene Energieversorgungskonzepte auf das Quartier auswirken. Vergleiche unterschiedliche Szenarien und erkunde, wie die Energieinfrastruktur der Zukunft aussehen könnte.",
            content_note:   "Die Inhalte dieser Seite werden mit größter Sorgfalt erstellt.",
            correctness_note:   "Für die Richtigkeit, Vollständigkeit und Aktualität der Inhalte können wir jedoch keine Gewähr übernehmen.",
            email_invite:   "Wir sind immer dankbar für Anregungen, Kritik und neue Ideen. Schreiben Sie uns gerne:"
        },
        imprint: {
            title:          "Impressum & Haftungsausschluss",
            short_title:    "Impressum",

        },
        privacy_policy: {
            title:      "Datenschutzerklärung"
        },

        helper: {
            link:           "Webseite 🡵",
            short_link:     "🡵",
        },



        measureLabels: {
            roof:        "Dach / Oberste Geschossdecke",
            ext_wall:    "Außenwände",
            basem_wall:  "Kellerwände",
            floor:       "Fußboden / Kellerdecke",
            window:      "Fenster",
            roof_window: "Dachfenster",
            door:        "Tür",
            heating:     "Heizleitungen",

            loc_ext:            "Außendämmung",
            loc_int:            "Innendämmung",

            spec_pitched:       "Schrägdach",
            spec_horizontal:    "Flachdach",
            spec_accessible:    "Dachboden begehbar",
            spec_nonaccessible: "Dachboden nicht begehbar",
            spec_cellar:        "Kellerdecke",
            spec_soil:          "Bodenplatte",
            spec_3WSV:          "Dreifachverglasung",
            spec_2WSV:          "Zweifachverglasung",
            spec_PH:            "Passivhausfenster",
            spec_SFH:           "Einfamilienhaus",
            spec_MFH:           "Mehrfamilienhaus",
        },

        buildingType: {
            SFH:    "EFH – Einfamilienhaus",    // single family house
            MFH:    "MFH – Mehrfamilienhaus",   // multi-family house
            TH:     "RH – Reihenhaus",          // terraced house
            AB:     "HH – Hochhaus",            // ?
        },

        buildingAgeClass: {
            A: "A – vor 1859 (Pre-industriell)",
            B: "B – 1860–1918 (Gründerzeit)",
            C: "C – 1919–1948 (Zwischenkriegszeit)",
            D: "D – 1949–1957 (Frühe Nachkriegszeit)",
            E: "E – 1958–1968 (Wirtschaftswunder)",
            F: "F – 1969–1978 (Vor 1. Öl Krise)",
            G: "G – 1979–1983 (Nach 1. Öl Krise)",
            H: "H – 1984–1994 (Wärmeschutzverordnung 1984)",
            I: "I – 1995–2001 (Wärmeschutzverordnung 1995)",
            J: "J – 2002–2009 (EnEV 2002)",
            K: "K – 2010–2015 (EnEV 2009/2014)",
            L: "L – 2016+ (EnEV 2016/heute)",
        },

        retroFitSelector: {
            title:          "Sanierungsrechner (Prototyp)",
            short_title:    "Sanierungsrechner",
            sel_address:    "Wähle eine Adresse",
            sel_build:      "Ausgewähltes Gebäude",
            custom_select:  "Eigene Konfiguration",
            btn_calc:       "Berechnen",
            btn_show_build: "Gebäudeinformationen ändern",
            btn_hide_build: "Gebäudeinformationen ändern",

            build_data:     "Gebäudeinformationen",
            overview:       "Allgemein",
            build_type:     "Gebäudetype",
            build_type_iwu: "Größenklasse (IWU)",
            build_age:      "Baualtersklasse (IWU)",

            dimensions:     "Größen",
            floor_space:    "Wohnfläche",
            volume:         "Raumvolumen",
            room_height:    "Raumhöhe",
            heated_floors:  "Beheizte Stockwerke",
            res_units:      "Wohneinheiten",

            hull:           "Gebäudehülle",
            area_full:      "Gesamtfläche",

            insulation_thickness: "Dämmstärke",
            insulation_placement: "Dämmlage",
            insulation_spec:      "Ausführung",

            measures_panel: "Sanierungsmaßnahmen",
            pre_applied:    "Welche Maßnahmen wurden bereits durchgeführt?",
            to_apply:       "Welche Maßnahmen sollen in Zukunft durchgeführt werden?",
            custom_based_on: "Eigene Konfiguration basiert auf: ",

            costs_panel:    "Kosten",
            reset_costs:    "Zurücksetzen",
            i_con:          "Baukostenindex",
            i_loc:          "Ortsfaktor",
            acc:            "Baunebenkosten",
            price_heat:     "Wärmepreis",
            price_el:       "Strompreis",
            cop:            "COP Wärmepumpe",
        },

        retroFitResult: {
            //Labels
            retrofit:           "Sanierung",
            retrofit_load:      "Sanierung wird berechnet...",
            retrofit_select:    "Wähle eine existierende Adresse oder starte die Berechnung mit einer eigenen Konfiguration",
            prio_actions:       "Einzelmaßnahmen",
            prio_actions_sub:   "geordnet nach Kosteneffizienz",

            old:                "Ist-Zustand",
            new:                "Ziel-Zustand",

            demand:             "Wärmebedarf",
            specific_demand:    "Spezifischer Wärmebedarf",
            specific_demand_short:      "Spez. Wärmebedarf",


            demand_overview:    "Übersicht",
            demand_before:      "Wärmebedarf vor Sanierung",
            demand_pa:          "Wärmebedarf pro Jahr",
            demand_sqm:         "Wärmebedarf pro m²",
            demand_pa_sqm:      "Wärmebedarf pro Jahr pro m²",

            demand_after:       "Wärmebedarf nach Sanierung",
            demand_new_pa:      "Neuer Wärmebedarf pro Jahr",
            demand_new_sqm:     "Neuer Wärmebedarf pro m²",
            demand_save_pa:     "Energieeinsparung pro Jahr",
            demand_save_sqm:    "Energieeinsparung pro m²",
            demand_save_total:  "Gesamt-Energieeinsparung",

            cost:               "Kosten",
            cost_total:         "Gesamtkosten",
            costs_renovation:   "Investitionskosten",
            costs_renovation_incl_fix: "Investitionskosten (inkl. Fixkosten)",
            costs_renovation_excl_fix: "Investitionskosten (exkl. Fixkosten)",
            cost_sqm:           "Kosten pro m²",
            cost_fixed:         "Fixkosten",
            cost_fixed_sqm:     "Fixkosten pro m²",
            cost_fixed_expl:    "Architekturkosten, Gerüstkosten und Energieberatung",
            cost_fixed_excl:    "exkl. Fixkosten",
            cost_fixed_incl:    "inkl. Fixkosten",

            amortization:           "Amortisation",
            amortization_incl_fix:  "Amortisation (inkl. Fixkosten)",
            amortization_excl_fix:  "Amortisation (exkl. Fixkosten)",


            // Accordion
            new_consumption:    "Neuer Bedarf",
            saving:             "Energieeinsparung",
            saving_energy:      "Energieeinsparung",
            saving_energy_pct:  "Energieeinsparung (%)",
            saving_energy_cost: "Kosten Energieeinsparung",
            saving_costs_pa:    "Kostenersparnis",
            cost_efficiency:    "Kosteneffizienz",

            // Accordion content
            new_energy_demand:          "Neuer Wärmebedarf",
            saving_pa_short:            "Energieeinsparung /Jahr",
            saving_pa_sqm_short:        "Energieeinsparung /Jahr /m²",
            saving_pct_short:           "Energieeinsparung",
            energy_saving_euro_short:   "Energieeinsparung /€",
            cost_sqm_short:             "Kosten /m²",
            cost_cumulative:            "Kumulierte Kosten",
            cost_cumulative_short:      "Kum. Kosten",


            // Heating
            heating_estimate:           "Kostenschätzung für Wärmeversorgung",
            heating_estimate_sub:       "nach Sanierung (Ziel-Zustand) und falls realisierbar",
            heating_hp:                 "Wärmepumpe",
            heating_dh:                 "Fernwärme",
            energy_costs_year:          "Energiekosten",
            cost_install:               "Installationskosten",
            cost_connect:               "Anschlusskosten",
            heating_load:               "Heizlast",

            // Vis (line chart)
            x_axis_label:               "Kumulierte Kosten in Euro",
            y_axis_label:               "Bedarf in",
            point_now_label:            "Jetzt",

            // Chart titles and toggle
            chart_costs_title:      "Investitionskosten",
            chart_savings_title:    "Energieeinsparungen",
            chart_toggle_single:    "Einzeln anzeigen",
            chart_toggle_cumulative: "Kumulativ anzeigen",


        },
        units: {
            years:              "Jahre",
            pieces:             "stk.",
            percent:            "%",
            meter:              "m",
            sqm:                "m²",
            cqm:                "m³",
            euro:               "€",
            k_euro:             "k€",
            euro_year_short:    "€/a",
            euro_year:          "€/Jahr",
            euro_sqm:           "€/m²",
            kwh:                "kWh",
            kwh_pa:             "kWh/a",
            kwh_sqm:            "kWh/m²",
            kwh_pa_sqm:         "kWh/(m²·a)",
            kwh_euro_sqm:       "kWh/(€·m²)",
            kwh_euro:           "kWh/€",
            euro_kwh:           "€/kWh",
            kwatt:              "kW",

        },


        scenario: {
            title:          "Szenarienkarte",
            short_title:    "Karte",
        }
    },
    "en-US": {
        header: {
            title:          "Smart Green City: ",
            subtitle:       "District Energy Planning",
            switch_locale:  "Auf Deutsch wechseln 🇩🇪",
        },

        homepage: {
            title:          "Homepage",
            short_title:    "Home",

            project_descr_pre:       "This website is being developed as part of the Smart Green City project ",
            project_descr_highlight: "Energieplanung im Quartier",
            project_descr_post:      ". The development is led by the Numerical Optimization and Data Analysis & Visualization research groups at the University of Konstanz, in collaboration with Stadtwerke Konstanz and the City of Konstanz. The project is funded through the Model Projects Smart Cities programme of the Federal Ministry for Housing, Urban Development and Building.",
            label_retrofit: "Retrofit",
            label_scenario: "Scenarios",
            retrofit:         "The retrofit calculator analyses the future energy demand of individual buildings. Compare how different retrofit measures affect both energy demand and investment costs.",
            scenario:         "The scenario map shows how different energy supply concepts affect the neighbourhood. Compare different scenarios and explore what the energy infrastructure of the future could look like.",
            content_note:     "The content on this page is created with the utmost care.",
            correctness_note: "However, we cannot guarantee the accuracy, completeness, or currency of the information provided.",
            email_invite:     "We are always grateful for suggestions, feedback, and new ideas. Feel free to write to us:"
        },
        imprint: {
            title:          "Imprint & Disclaimer",
            short_title:    "Imprint",
        },
        privacy_policy: {
            title:          "Privacy Policy"
        },

        helper: {
            link:           "Website 🡵",
            short_link:     "🡵",
        },


        measureLabels: {
            roof:        "Roof / Topmost ceiling",
            ext_wall:    "Exterior wall",
            basem_wall:  "Cellar walls",
            floor:       "Ground floor / cellar ceiling",
            window:      "Windows",
            roof_window: "Roof windows",
            door:        "Door",
            heating:     "Heating channels",

            loc_ext:            "Exterior insulation",
            loc_int:            "Interior insulation",

            spec_pitched:       "Pitched roof",
            spec_horizontal:    "Flat roof",
            spec_accessible:    "Accessible",
            spec_nonaccessible: "Non-accessible",
            spec_cellar:        "Cellar",
            spec_soil:          "Soil",
            spec_3WSV:          "Triple glazing",
            spec_2WSV:          "Double glazing",
            spec_PH:            "Passive house",
            spec_SFH:           "SFH",
            spec_MFH:           "MFH",
        },

        buildingType: {
            SFH:    "SFH – Single Family House",    // single family house
            MFH:    "MFH – Multi-Family House",     // multi-family house
            TH:     "TH – Terraced House",          // terraced house
            AB:     "AB – Highrise",                // ?
        },

        buildingAgeClass: {
            A: "A – vor 1859 (Pre-industrial)",
            B: "B – 1860–1918 (Founders' era)",
            C: "C – 1919–1948 (Interwar period)",
            D: "D – 1949–1957 (Early post-war)",
            E: "E – 1958–1968 (Economic miracle)",
            F: "F – 1969–1978 (Before 1st oil crisis)",
            G: "G – 1979–1983 (After 1st oil crisis)",
            H: "H – 1984–1994 (Thermal insulation regulation 1984)",
            I: "I – 1995–2001 (Thermal insulation regulation 1995)",
            J: "J – 2002–2009 (EnEV 2002)",
            K: "K – 2010–2015 (EnEV 2009/2014)",
            L: "L – 2016+ (EnEV 2016/today)",
        },
        retroFitSelector: {
            title:          "Retrofit Calculator (Prototyp)",
            short_title:    "Retrofit Calculator",
            sel_address:    "Select an Address",
            sel_build:      "Selected Building",
            custom_select:  "Custom Configuration",
            btn_calc:       "Calculate",
            btn_show_build: "Edit Building Information",
            btn_hide_build: "Edit Building Information",

            build_data:     "Building Data",
            overview:       "General",
            build_type:     "Building Typology",
            build_type_iwu: "Building Type (IWU)",
            build_age:      "Building Age Class (IWU)",

            dimensions:     "Dimensions",
            floor_space:    "Living Area",
            volume:         "Room Volume",
            room_height:    "Room Height",
            heated_floors:  "Heated Floors",
            res_units:      "Residential Units",

            hull:           "Envelope",
            area_full:      "Total Area",

            insulation_thickness: "Insulation Thickness",
            insulation_placement: "Insulation Placement",
            insulation_spec:      "Specification",

            measures_panel: "Retrofit Measures",
            pre_applied:    "Which measures have already been implemented?",
            to_apply:       "Which measures should be implemented in the future?",
            custom_based_on: "Custom configuration based on: ",

            costs_panel:    "Costs",
            reset_costs:    "Reset to Defaults",
            i_con:          "Construction Cost Index",
            i_loc:          "Local Factor",
            acc:            "Ancillary Costs",
            price_heat:     "Heat Price",
            price_el:       "Electricity Price",
            cop:            "Heat Pump COP",
        },

        retroFitResult: {
            //Labels
            retrofit:           "Retrofit",
            retrofit_load:      "Calculating retrofit...",
            retrofit_select:    "Select and existing address or start a calculation for your custom configuration",
            prio_actions:       "Individual measures",
            prio_actions_sub:   "ordered by cost efficiency",

            old:                "Current State",
            new:                "Target State",

            demand:             "Heat demand",
            specific_demand:    "Specific Energy Demand",
            specific_demand_short:      "Spec. Energy Demand",

            demand_overview:    "Overview",
            demand_before:      "Heat demand before retrofit",
            demand_pa:          "Heat demand per year",
            demand_sqm:         "Heat demand per m²",
            demand_pa_sqm:      "Heat demand per year per m²",

            demand_after:       "Heat demand after retrofit",
            demand_new_pa:      "New heat demand per year",
            demand_new_sqm:     "New heat demand per m²",
            demand_save_pa:     "Energy savings per year",
            demand_save_sqm:    "Energy savings per m²",
            demand_save_total:  "Total savings",

            cost:               "Costs",
            cost_total:         "Total costs",
            costs_renovation:   "Investment Costs",
            costs_renovation_incl_fix: "Investment Costs (incl. Fixed Costs)",
            costs_renovation_excl_fix: "Investment Costs (excl. Fixed Costs)",
            cost_sqm:           "Cost per m²",
            cost_fixed:         "Fixed costs",
            cost_fixed_sqm:     "Fixed costs per m²",
            cost_fixed_expl:    "Architecture, scaffolding and energy consulting fees",
            cost_fixed_excl:    "excl. fixed costs",
            cost_fixed_incl:    "incl. fixed costs",

            amortization:       "Amortization",
            amortization_incl_fix: "Amortization (incl. Fixed Costs)",
            amortization_excl_fix: "Amortization (excl. Fixed Costs)",


            // Accordion
            new_consumption:    "New demand",
            saving:             "Savings",
            saving_energy:      "Energy Savings",
            saving_energy_pct:  "Energy Savings (%)",
            saving_cost:        "Cost Savings",
            saving_costs_pa:    "Cost Savings per Year",

            cost_efficiency:    "Cost Efficiency",

            // Accordion content
            new_energy_demand:          "New heat demand",
            saving_pa_short:            "Savings /year",
            saving_pa_sqm_short:        "Savings /year /m²",
            energy_saving_euro_short:   "Energy savings /€",
            cost_sqm_short:             "Cost /m²",
            cost_cumulative:            "Cumulative costs",
            cost_cumulative_short:      "Cum. costs",

            // Heating
            heating_estimate:           "Presumed Costs for Heating Generation",
            heating_estimate_sub:       "after retrofit (target state) and if feasible",
            heating_hp:                 "Heat pump",
            heating_dh:                 "District Heating",
            energy_costs_year:          "Energy Costs",
            cost_install:               "Installation Cost",
            cost_connect:               "Connection Cost",
            heating_load:               "Heating Load",


            // Vis (line chart)
            x_axis_label:               "Cumulative Costs in Euro ",
            y_axis_label:               "Demand in",
            point_now_label:            "Now",

            chart_costs_title:      "Investment Costs",
            chart_savings_title:    "Energy Savings",
            chart_toggle_single:    "Show Individual",
            chart_toggle_cumulative: "Show Cumulative",

        },
        units: {
            years:              "years",
            pieces:             "stk.",
            percent:            "%",
            meter:              "m",
            sqm:                "m²",
            cqm:                "m³",
            euro:               "€",
            k_euro:             "k€",
            euro_year_short:    "€/a",
            euro_year:          "€/year",
            euro_sqm:           "€/m²",
            kwh:                "kWh",
            kwh_pa:             "kWh/a",
            kwh_sqm:            "kWh/m²",
            kwh_pa_sqm:         "kWh/(m²·a)",
            kwh_euro_sqm:       "kWh/(€·m²)",
            kwh_euro:           "kWh/€",
            euro_kwh:           "€/kWh",
            kwatt:              "kW",

        },

        scenario: {
            title:          "Scenario Map",
            short_title:    "Map",
        }
    }
} as const;


export type TranslationLocale = "de-DE" | "en-US"
export type TranslationCategory = keyof typeof translationLookup["de-DE"];

/**
 * Transforms a nested translation object into a mirror structure where every
 * leaf value is replaced with its own dot-path string, e.g.:
 *   { units: { euro: "€" } }  →  { units: { euro: "units.euro" } }
 * This allows IDEs to autocomplete valid translation paths at compile time.
 */
export type PathBuilder<T> = {
    [K in keyof T & string]: T[K] extends Record<string, string>
        ? { [SK in keyof T[K] & string]: `${K}.${SK}` }
        : never;
};

/**
 * Builds the actual path builder object at module load time.
 * Mirrors the shape of the lookup but replaces every string value
 * with its dot-path key — the resulting object is only used for
 * type-safe path access via `tl`, not for reading translations.
 * Actual translation values are defined in `translationLookup` above.
 */
const buildPaths = <T extends Record<string, Record<string, string>>>(obj: T): PathBuilder<T> => {
    return Object.fromEntries(
        Object.keys(obj).map((category) => [
            category,
            Object.fromEntries(
                Object.keys(obj[category]).map((key) => [key, `${category}.${key}`])
            )
        ])
    ) as PathBuilder<T>;
};

/** The static mirror type of the translation lookup, with dot-paths as leaf values. */
export type StaticTranslationLookup = PathBuilder<typeof translationLookup["de-DE"]>

/** Union of all valid dot-path strings, e.g. "units.euro" | "measureLabels.roof" | ... */
export type TranslationPath = {
    [C in TranslationCategory]: {
        [K in keyof StaticTranslationLookup[C] & string]: StaticTranslationLookup[C][K]
    }[keyof StaticTranslationLookup[C] & string]
}[TranslationCategory];

/**
 * Static path builder object — use this to access translation keys with full autocomplete and compile-time safety.
 * Pass the result into `t()` for resolution.
 * Actual translation values live in `translationLookup` above, not here.
 *
 * @example
 *   t(tl.units.euro)           // → "€"  (in de-DE)
 *   t(tl.measureLabels.roof)   // → "Dach / Oberste Geschossdecke"
 */
export const tl = buildPaths(translationLookup["de-DE"]);


