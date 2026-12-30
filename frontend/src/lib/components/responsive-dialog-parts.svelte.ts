import { MediaQuery } from "svelte/reactivity";
import * as AlertDialog from "$lib/components/ui/alert-dialog/index.js";
import * as Dialog from "$lib/components/ui/dialog/index.js";
import * as Drawer from "$lib/components/ui/drawer/index.js";

const isMobile = new MediaQuery("max-width: 49.999rem");

export function isMobileDialog() {
  return isMobile.current;
}

export function dialogParts(alert: true): typeof Drawer | typeof AlertDialog;
export function dialogParts(alert?: false): typeof Drawer | typeof Dialog;
export function dialogParts(alert = false) {
  if (isMobile.current) return Drawer;
  return alert ? AlertDialog : Dialog;
}
