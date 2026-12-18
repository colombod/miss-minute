// Inputs in the bit order exported by contracts/Minute.lean.
export function allow(user, explicit, heard, same, fresh, online) {
  return [user, explicit, heard, same, fresh, online].every(x => x === true)
}
export function audible(open, generation, now) {
  return open && generation === now
}
