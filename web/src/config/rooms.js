export function buildRoomList(metadata) {
  const order = [
    'living',
    'entrance',
    'kitchen',
    'yard',
    'hallway',
    'bedroom2',
    'bedroom3',
    'master',
    'bath2',
    'master_bath',
  ];
  const dimsMap = {
    living: metadata.clear_room_dimensions_m?.living_dining_main,
    bedroom2: metadata.clear_room_dimensions_m?.bedroom_2,
    bedroom3: metadata.clear_room_dimensions_m?.bedroom_3,
    master: metadata.clear_room_dimensions_m?.master_bedroom_main,
    kitchen: metadata.clear_room_dimensions_m?.kitchen,
    yard: metadata.clear_room_dimensions_m?.yard,
    bath2: metadata.clear_room_dimensions_m?.bath_2,
    master_bath: metadata.clear_room_dimensions_m?.master_bath,
  };
  return order
    .filter((k) => metadata.rooms[k])
    .map((key) => {
      const r = metadata.rooms[key];
      const d = dimsMap[key];
      const cx = (r.box.min[0] + r.box.max[0]) / 2;
      const cz = (r.box.min[2] + r.box.max[2]) / 2;
      return {
        key,
        label: r.label,
        dimsText: d ? `${d[0].toFixed(2)} × ${d[1].toFixed(2)} m` : '',
        box: r.box,
        center: [cx, r.box.min[1], cz],
        spawn: r.spawn,
        look: r.look,
      };
    });
}
