import { RED_TEAM } from '../constants/executives';
import type { Meeting } from '../services/api';

export interface BoardModes {
  sharkTank: boolean;
  investorLens: boolean;
  redTeam: boolean;
}

export const boardModes = (meeting?: Meeting | null): BoardModes => ({
  sharkTank: meeting?.meeting_type.includes('shark_tank') ?? false,
  investorLens: meeting?.meeting_type.includes('investor_lens') ?? false,
  redTeam: meeting?.executives.includes(RED_TEAM) ?? false,
});

/** The description without the bracketed capital, stage and update notes appended to it. */
export const pitchOnly = (description: string) => description.split(/\n\n\[[A-Z]/)[0];

export const errorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error));
