export type ColorValueHex = `#${string}`;

const ENERGY_DEMAND_COLORS: { max: number; color: ColorValueHex }[] = [
    { max: 30,  color: "#008000" }, // A+
    { max: 50,  color: "#00b050" }, // A
    { max: 75,  color: "#92d050" }, // B
    { max: 100, color: "#ffff00" }, // C
    { max: 130, color: "#ffc000" }, // D
    { max: 160, color: "#ff9900" }, // E
    { max: 200, color: "#ff6600" }, // F
    { max: 250, color: "#ff0000" }, // G
];

export const getEnergyDemandColor = (value: number): ColorValueHex => {
    return ENERGY_DEMAND_COLORS.find(e => value <= e.max)?.color ?? "#c00000"; // H
};

export const getEnergyTextColor = (hexColor: string): string => {
    const r = parseInt(hexColor.slice(1, 3), 16);
    const g = parseInt(hexColor.slice(3, 5), 16);
    const b = parseInt(hexColor.slice(5, 7), 16);
    const brightness = (r * 299 + g * 587 + b * 114) / 1000;
    return brightness > 128 ? "#000000" : "#ffffff";
};

export const sortByAddressName = <T extends { name: string }>(items: T[]): T[] => {
    // Regex to parse: "Street Name 42" or "Street Name 42a" or "Street Name 42 Apt B"
    const parseAddress = (name: string) => {
        const match = name.match(/^(.*?)\s+(\d+)\s*(.*)$/);
        if (!match) return { street: name, num: 0, addendum: '' };

        return {
            street: match[1].trim(),
            num: parseInt(match[2], 10),
            addendum: match[3].trim(),
        };
    };

    return [...items].sort((a, b) => {
        const pa = parseAddress(a.name);
        const pb = parseAddress(b.name);

        // 1. Sort by street name alphabetically
        const streetCmp = pa.street.localeCompare(pb.street, undefined, {
            sensitivity: 'base',
        });
        if (streetCmp !== 0) return streetCmp;

        // 2. Sort by house number ascending
        if (pa.num !== pb.num) return pa.num - pb.num;

        // 3. No addendum comes before any addendum
        if (!pa.addendum && pb.addendum) return -1;
        if (pa.addendum && !pb.addendum) return 1;

        // 4. Both have addendum → alphabetically
        return pa.addendum.localeCompare(pb.addendum, undefined, {
            sensitivity: 'base',
        });
    });
}