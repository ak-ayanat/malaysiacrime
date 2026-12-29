// All marker images are served locally; no arbitrary icon URLs are loaded.
function localCrimeIcon(path) {
    return L.icon({
        iconUrl: '{{ MEDIA_URL|escapejs }}images/icons/' + path,
        iconSize: [39, 39], iconAnchor: [20, 39], popupAnchor: [0, -39]
    });
}
var G_DEFAULT_ICON = L.icon({
    iconUrl: '{{ MEDIA_URL|escapejs }}images/icons/marker.png',
    iconSize: [20, 34], iconAnchor: [10, 34], popupAnchor: [0, -34]
});
var REMPIT_ICON = localCrimeIcon('rempit/image.png');
var GUN_ICON = localCrimeIcon('gun/image.png');
var PARANG_ICON = localCrimeIcon('parang/image.png');
var RAPE_ICON = localCrimeIcon('rape/image.png');
var SKULL_ICON = localCrimeIcon('skull/image.png');
var CRIME_ICONS = {
    G_DEFAULT_ICON: G_DEFAULT_ICON, REMPIT_ICON: REMPIT_ICON, GUN_ICON: GUN_ICON,
    PARANG_ICON: PARANG_ICON, RAPE_ICON: RAPE_ICON, SKULL_ICON: SKULL_ICON
};
function crimeIconName(name) {
    return Object.prototype.hasOwnProperty.call(CRIME_ICONS, name) ? name : 'G_DEFAULT_ICON';
}
function crimeIcon(name) { return CRIME_ICONS[crimeIconName(name)]; }
