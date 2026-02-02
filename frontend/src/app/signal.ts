import { signal } from "@angular/core";
import { Proposal } from "./interfaces/proposal";

export const eventsSignal = signal<any[]>([]);

export const proposalsSignal = signal<Proposal[]>([]);