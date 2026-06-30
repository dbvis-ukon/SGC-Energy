import axios from "axios";

interface RandomNumberResponse {
    randomNumber: number; // Match the API's JSON structure
}

export type ApiTarget = 'backend' | 'opt';
/**
 * Helper function to get the correct target url depending on the respective back ends name/shorthand
 * @param target
 */
export const getBasePath = (target: ApiTarget): string => {
    switch (target) {
        case 'opt':
            return '/api/opt';
        case 'backend':
        default:
            return '/api/backend';
    }
};

/**
 * Extracts a readable message from an unknown error object.
 * @param error - The error object to process.
 * @returns A string describing the error.
 */
export const getErrorMessage = (error: unknown): string => {
    if (axios.isAxiosError(error)) {
        return error.response?.data?.message || error.message || 'An Axios error occurred.';
    }
    if (error instanceof Error) {
        return error.message;
    }
    return 'An unknown error occurred.';
};

/**
 * Test function to get a random number
 * @returns A promise to a random number <RandomNumberResponse>
 */
export const getRandomNumber = async (
    target: ApiTarget = 'backend'  // default = backend
): Promise<RandomNumberResponse> => {
    try {
        const base = getBasePath(target);
        // Perform the API request
        const response = await axios.get<RandomNumberResponse>(`${base}/random-number`);

        // Extract and return the response data
        return response.data;
    } catch (error: unknown) {
        // Handle errors and rethrow for calling code to handle if needed
        if (axios.isAxiosError(error)) {
            throw new Error(`Axios error: ${error.response?.data?.message || error.message}`);
        } else {
            throw new Error('An unknown error occurred');
        }
    }
};

/**
 * Test function to get a random number tunneled from the optimization back end
 * @returns A promise to a random number <RandomNumberResponse>
 */
export const getTunneledRandomNumber = async (): Promise<RandomNumberResponse> => {
    try {
        const base = getBasePath('opt');
        // Perform the API request
        const response = await axios.get<RandomNumberResponse>(`${base}/tunnel/random-number`);

        // Extract and return the response data
        return response.data;
    } catch (error: unknown) {
        // Handle errors and rethrow for calling code to handle if needed
        if (axios.isAxiosError(error)) {
            throw new Error(`Axios error: ${error.response?.data?.message || error.message}`);
        } else {
            throw new Error('An unknown error occurred');
        }
    }
};



