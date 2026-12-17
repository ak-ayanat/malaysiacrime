/* Run with: node tests/maps.test.js */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const fields = {};
['lat', 'lng', 'zoom', 'top', 'right', 'bottom', 'left', 'icon', 'icon_default', 'icon_gun'].forEach(name => {
    fields['id_' + name] = {value: '', setAttribute() {}};
});
const events = {};
let center = {lat: 0, lng: 101.5};
let selectedIcon;
let markerPosition;
const map = {
    getCenter: () => center,
    getZoom: () => 0,
    getBounds: () => ({getNorth: () => 5, getEast: () => 103, getSouth: () => -1, getWest: () => 100}),
    on: (event, handler) => { events[event] = handler; }
};
const context = vm.createContext({
    document: {getElementById: id => fields[id]},
    L: {
        icon: options => options,
        marker: (position, options) => {
            selectedIcon = options.icon;
            markerPosition = position;
            return {addTo() { return this; }, setLatLng(value) {markerPosition = value;},
                    setIcon(value) {selectedIcon = value;}};
        }
    }
});
vm.runInContext(fs.readFileSync('main/templates/main/icons.js', 'utf8').replace(/{{ MEDIA_URL\|escapejs }}/g, '/static/'), context);
vm.runInContext(fs.readFileSync('static/javascript/maps.js', 'utf8'), context);
assert.equal(context.CrimeMaps.number('0', 9), 0);
assert.equal(context.CrimeMaps.number('', 9), 9);
assert.equal(context.CrimeMaps.number('invalid', 9), 9);
for (const value of ['https://evil.example/icon.png', '__proto__', 'constructor', 'unknown']) {
    assert.equal(context.crimeIcon(value), context.G_DEFAULT_ICON);
}
assert.equal(context.crimeIcon('GUN_ICON').iconUrl, '/static/images/icons/gun/image.png');
context.CrimeMaps.sync(map, true);
assert.equal(fields.id_lat.value, 0);
assert.equal(fields.id_zoom.value, 0);
assert.equal(fields.id_top.value, 5);
assert.equal(fields.id_left.value, 100);
center = {lat: 2, lng: 102};
events['moveend zoomend']();
assert.equal(fields.id_lat.value, 2);
context.CrimeMaps.picker(map, 'GUN_ICON');
assert.equal(fields.id_icon.value, 'GUN_ICON');
assert.equal(selectedIcon, context.GUN_ICON);
fields.id_icon_default.onclick();
assert.equal(fields.id_icon.value, 'G_DEFAULT_ICON');
assert.equal(selectedIcon, context.G_DEFAULT_ICON);
center = {lat: 3, lng: 103};
events.move();
assert.equal(markerPosition, center);
fields.id_icon_gun.onkeydown({key: 'Enter', preventDefault() {}});
assert.equal(fields.id_icon.value, 'GUN_ICON');
for (const icon of Object.values(context.CRIME_ICONS)) {
    assert.ok(fs.existsSync(icon.iconUrl.replace('/static/', 'static/')));
}
console.log('Map helper tests passed: coordinates, bounds, icon selection, keyboard controls, local assets.');
